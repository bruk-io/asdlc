"""Where a document's marks and links are, and what each link points at.

A mark is what asdlc reads in a document: its frontmatter, its cited headings, the
properties under them and the ids of requirements. A link is a mention of something
that exists: a heading, an intent, a task, a file or a pull request. Whoever shows
a document asks here, and holds no rule about documents of its own.
"""

import re
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import quote

from asdlc.domain.documents import (
    Document,
    Kind,
    Mark,
    fences,
    frontmatter,
    headings,
    label,
    place,
)


class Sort(StrEnum):
    """What a span is."""

    FRONTMATTER = "frontmatter"
    REQUIREMENT_HEADING = "requirement-heading"
    QUESTION_HEADING = "question-heading"
    CONCERN_HEADING = "concern-heading"
    STEP_HEADING = "step-heading"
    PROPERTY = "property"
    REQUIREMENT = "requirement"
    QUESTION = "question"
    CONCERN = "concern"
    STEP = "step"
    INTENT = "intent"
    TASK = "task"
    FILE = "file"
    PULL_REQUEST = "pull-request"


@dataclass(frozen=True)
class Target:
    """What a link points at: a document and maybe a heading in it, or a page."""

    document: str = ""
    heading: str = ""  # as `label` gives it
    url: str = ""


@dataclass(frozen=True)
class Span:
    """A run of a document's characters, from `start` up to and not with `end`."""

    start: int
    end: int
    sort: Sort
    target: Target | None = None


@dataclass(frozen=True)
class Known:
    """Everything a document can point at."""

    documents: Sequence[Document]
    files: Mapping[str, str] = frozendict()  # a path in the repository, its page
    pulls: Mapping[int, str] = frozendict()  # a pull request's number, its page


_HEADINGS = frozendict(
    {
        Mark.REQUIREMENT: Sort.REQUIREMENT_HEADING,
        Mark.QUESTION: Sort.QUESTION_HEADING,
        Mark.CONCERN: Sort.CONCERN_HEADING,
        Mark.STEP: Sort.STEP_HEADING,
    }
)
_MENTIONS = frozendict(
    {
        Mark.REQUIREMENT: Sort.REQUIREMENT,
        Mark.QUESTION: Sort.QUESTION,
        Mark.CONCERN: Sort.CONCERN,
        Mark.STEP: Sort.STEP,
    }
)
# The document that holds a heading, after the one the mention is in. A spec
# copies its intent's questions, and the intent is where they were asked.
_HOLDERS = frozendict(
    {
        Mark.REQUIREMENT: (Kind.SPEC,),
        Mark.QUESTION: (Kind.INTENT, Kind.SPEC),
        Mark.CONCERN: (Kind.SPEC,),
        Mark.STEP: (Kind.PLAN,),
    }
)

# What may be a mention, longest first. A web address is taken whole, so that
# nothing inside one is read as a path or an id.
_MENTION = re.compile(
    r"""
    (?P<address>https?://[^\s<>()\[\]"'`]+)
    | (?P<pull>
        (?:\b(?:PRs?|[Pp]ull[ ]requests?)[ ]|(?<![\w&])) \#(?P<hash>\d+)\b
        | \b(?:PR|[Pp]ull[ ]request)[ ](?P<plain>\d+)\b
      )
    | \b(?P<word>[Ss]tep|[Tt]ask)(?P<many>s?)[ ]
      (?P<numbers>\d+(?:,[ ]\d+)*(?:,?[ ](?:and|or|to)[ ]\d+)?)\b
    | (?P<token>[\w.@/-]+)
    """,
    re.VERBOSE,
)
_NUMBER = re.compile(r"\d+")
_ID = re.compile(r"(?:(?P<slug>[\w-][\w.-]*)\.)?(?P<label>[RQC]\d+)")
# Ids written together, as in `R1-R3` and `R1/R2`.
_IDS = re.compile(r"[RQC]\d+(?:[-/][RQC]\d+)+")
_ONE_ID = re.compile(r"[RQC]\d+")
# The lines whose value names an intent, in the frontmatter and under a step.
_NAMES_INTENT = re.compile(r"(?:parent|- intent): ")


def file_pages(page: str, prefix: str, paths: Collection[str]) -> dict[str, str]:
    """Give the page on GitHub, at `main`, of each file of a repository.

    `page` is the repository's own. `paths` are from its root, and each is given
    from `prefix`, the folder whose documents are read: empty, or ending in `/`.
    """
    return {
        path.removeprefix(prefix): f"{page}/blob/main/{quote(path)}"
        for path in paths
        if path.startswith(prefix)
    }


def _open_lines(text: str) -> Iterator[tuple[int, str]]:
    """Give each line outside a code fence, with where it starts."""
    lines = text.split("\n")
    fenced, _ = fences(lines, indented=True)
    at = 0
    for index, line in enumerate(lines):
        if index not in fenced:
            yield at, line
        at += len(line) + 1


def pulls_named(text: str) -> frozenset[int]:
    """Give the numbers a text mentions as pull requests, there or not."""
    return frozenset(
        int(found["hash"] or found["plain"])
        for _, line in _open_lines(text)
        for found in _MENTION.finditer(line)
        if found["pull"]
    )


class _Reader:
    """Reads the mentions in one document, which is at `path`."""

    def __init__(self, path: str, known: Known) -> None:
        where = place(path)
        self.path = path
        self.slug = where[1] if where else ""
        self.known = known
        self.intents = {
            d.slug: d.path for d in known.documents if d.kind is Kind.INTENT
        }
        self.tasks = {
            f"{d.slug}/{d.task}": d.path for d in known.documents if d.kind is Kind.TASK
        }
        self.held = {
            (d.path, label(item)): d.path for d in known.documents for item in d.items
        }
        # A task's own plan is not where its intent's steps are.
        self.at = {(d.slug, d.kind): d.path for d in known.documents if not d.task}

    def heading(self, mark: Mark, cited: str, slug: str) -> Target | None:
        """Find a cited heading; the document's own comes before the intent's."""
        own = [self.path] if slug == self.slug else []
        holders = [self.at.get((slug, kind), "") for kind in _HOLDERS[mark]]
        for path in (*own, *holders):
            if (path, cited) in self.held:
                return Target(document=path, heading=cited)
        return None

    def id(self, start: int, written: str) -> Span | None:
        """Read an id. One of a requirement is a mark, there or not."""
        found = _ID.fullmatch(written)
        if found is None:
            return None
        mark = Mark(found["label"][0])
        target = self.heading(mark, found["label"], found["slug"] or self.slug)
        if target is None and mark is not Mark.REQUIREMENT:
            return None
        return Span(start, start + len(written), _MENTIONS[mark], target)

    def token(self, start: int, word: str, named: bool) -> Span | None:
        """Read one word, as a file, a task, an intent or an id.

        `named` says that the word stands where a name does, in backticks or as a
        value. An intent's slug that is one plain word, such as `claims`, is read
        as its name only there.
        """
        end = start + len(word)
        if page := self.known.files.get(word):
            return Span(start, end, Sort.FILE, Target(url=page))
        for task in (word, word.removeprefix("task/"), f"{self.slug}/{word}"):
            if path := self.tasks.get(task):
                return Span(start, end, Sort.TASK, Target(document=path))
        if (path := self.intents.get(word)) and (named or "-" in word):
            return Span(start, end, Sort.INTENT, Target(document=path))
        return self.id(start, word)

    def numbered(self, start: int, end: int, word: str, number: str) -> Span | None:
        """Read `step 2` or `task 02`, each in the document's own intent."""
        if word.lower() == "step":
            target = self.heading(Mark.STEP, f"{Mark.STEP} {int(number)}", self.slug)
            return Span(start, end, Sort.STEP, target) if target else None
        begins = f"{self.slug}/{number}-"
        paths = [path for task, path in self.tasks.items() if task.startswith(begins)]
        if len(paths) != 1:
            return None
        return Span(start, end, Sort.TASK, Target(document=paths[0]))

    def line(self, at: int, line: str) -> Iterator[Span | None]:
        """Read the mentions in a line that starts at `at`."""
        value = _NAMES_INTENT.match(line)
        for found in _MENTION.finditer(line):
            start = at + found.start()
            if found["pull"]:
                number = int(found["hash"] or found["plain"])
                if page := self.known.pulls.get(number):
                    end = at + found.end()
                    yield Span(start, end, Sort.PULL_REQUEST, Target(url=page))
            elif found["word"]:
                first = at + found.start("numbers")
                for each in _NUMBER.finditer(found["numbers"]):
                    # The word is part of the link when it goes with one number.
                    alone = each[0] == found["numbers"]
                    begins = start if alone else first + each.start()
                    ends = first + each.end()
                    yield self.numbered(begins, ends, found["word"], each[0])
            elif word := found["token"]:
                if word not in self.known.files:
                    word = word.rstrip("./-")  # the end of a sentence, or a folder
                if _IDS.fullmatch(word):
                    for each in _ONE_ID.finditer(word):
                        yield self.id(start + each.start(), each[0])
                    continue
                before, after = found.start(), found.start() + len(word)
                ticked = line[before - 1 : before] == line[after : after + 1] == "`"
                valued = value is not None and before == value.end()
                yield self.token(start, word, ticked or valued)


def spans(path: str, text: str, known: Known) -> tuple[Span, ...]:
    """Find the marks and links in a document's text.

    They are in the order they start, and one that holds another comes before it.
    Of two, one holds the other or they do not touch. No mention in a code fence is
    one.
    """
    body = frontmatter(text)[1]
    at = len(text) - len(body)
    reader = _Reader(path, known)
    found: list[Span | None] = []
    if at:
        found.append(Span(0, len(text[:at].rstrip("\n")), Sort.FRONTMATTER))
        for start, line in _open_lines(text[:at]):
            found += reader.line(start, line)

    lines = body.split("\n")
    starts = [at]
    for line in lines:
        starts.append(starts[-1] + len(line) + 1)
    titles: dict[int, int] = {}  # where a cited heading starts, and its title
    for index, item, props in headings(body):
        start, line = starts[index], lines[index]
        found.append(Span(start, start + len(line), _HEADINGS[item.mark]))
        titles[start] = line.index(":") + 1
        for under in props:
            end = starts[under] + len(lines[under])
            found.append(Span(starts[under], end, Sort.PROPERTY))
    for offset, line in _open_lines(body):
        start = at + offset
        skipped = titles.get(start, 0)  # a heading's own id is no mention
        found += reader.line(start + skipped, line[skipped:])
    return tuple(
        sorted(
            (span for span in found if span is not None),
            key=lambda span: (span.start, -span.end),
        )
    )
