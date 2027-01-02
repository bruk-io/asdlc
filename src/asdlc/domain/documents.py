"""A document: one Markdown file under `intent/<slug>/`, parsed.

Each document starts with flat frontmatter and marks the things other documents cite
with a heading and a short list of properties:

    ### R1: Status updates within 2 seconds of a change
    - replaces: claims-status.R3

A document holds what a person declared. State is worked out elsewhere and has no
place to be written here: an unknown key or property is a finding.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath


class Kind(StrEnum):
    INTENT = "intent"
    SPEC = "spec"
    PLAN = "plan"
    TASK = "task"
    CLOSED = "closed"


class Mark(StrEnum):
    """The prefix of a heading that other documents cite."""

    REQUIREMENT = "R"
    QUESTION = "Q"
    CONCERN = "C"
    STEP = "Step"


@dataclass(frozen=True)
class Finding:
    """One thing wrong with a document, and the rule it breaks."""

    path: str
    rule: str
    message: str
    # The other intents this concerns: those a finding was left out for because of it.
    concerns: tuple[str, ...] = ()


@dataclass(frozen=True)
class Item:
    """A cited heading: `### R1: title` and the `- key: value` lines under it."""

    mark: Mark
    number: int
    title: str
    props: frozendict[str, str]
    repeated: tuple[str, ...] = ()  # the keys written more than once; the last won


@dataclass(frozen=True)
class Document:
    path: str
    kind: Kind
    slug: str
    task: str | None  # the task folder, for a task.md or a task's own plan.md
    title: str  # the first heading, without its 'Intent:' or 'Task:' prefix
    meta: frozendict[str, str | tuple[str, ...]]
    items: tuple[Item, ...]
    sections: frozendict[str, tuple[str, ...]]  # each '## heading', its lines


# The sections a rule reads. The names are the course's.
FILES = "Files that change"
CONSTRAINTS = "Constraints"
CONSTRAINTS_MET = "How each constraint in the intent is met"

_FILES = frozendict(
    {
        "intent.md": Kind.INTENT,
        "spec.md": Kind.SPEC,
        "plan.md": Kind.PLAN,
        "closed.md": Kind.CLOSED,
    }
)
_REQUIRED = frozendict(
    {
        Kind.INTENT: ("author",),
        Kind.SPEC: (),
        Kind.PLAN: (),
        Kind.TASK: ("step", "delivers"),
        Kind.CLOSED: ("author",),
    }
)
_OPTIONAL = frozendict(
    {
        Kind.INTENT: ("parent",),
        Kind.SPEC: ("policies", "retires"),
        Kind.PLAN: (),
        Kind.TASK: ("depends", "size"),
        Kind.CLOSED: (),
    }
)
_LISTS = frozenset({"policies", "retires", "delivers", "depends"})
_MARKS = frozendict(
    {
        Kind.INTENT: (Mark.QUESTION,),
        Kind.SPEC: (Mark.REQUIREMENT, Mark.QUESTION, Mark.CONCERN),
        Kind.PLAN: (Mark.STEP,),
        Kind.TASK: (),
        Kind.CLOSED: (),
    }
)
_PROPS = frozendict(
    {
        Mark.REQUIREMENT: ("replaces",),
        Mark.QUESTION: ("answer",),
        Mark.CONCERN: ("owner",),
        Mark.STEP: ("delivers", "intent"),
    }
)

# What to do in place of a second line, for the properties that tempt one.
_ONCE = frozendict(
    {
        "replaces": ": to end two requirements, write a requirement for each",
        "delivers": ": list what a step delivers on one line, as 'R1, R2'",
    }
)

_KEY = re.compile(r"([a-z][a-z-]*): (\S.*)")
_ITEM = re.compile(r"### (Step |[RQC])(\d+): (\S.*)")
_NEARLY_ITEM = re.compile(r"### (Step |[RQC]) ?\d")
_PROP = re.compile(r"- ([a-z][a-z-]*): (\S.*)")
_TITLE = re.compile(r"# (?:(?:Intent|Spec|Plan|Task|Closed): )?(\S.*)")
_SECTION = re.compile(r"## (\S.*)")
_CELL = re.compile(r"(?<!\\)\|")
_RULE = re.compile(r":?-+:?")
# A list item that names a requirement to replace, however it is spelt.
_REPLACES = re.compile(
    r"\s*[-*+]\s+replaces\s*:\s*`?(?:[\w-]+\.)?r\d+\b", re.IGNORECASE
)
# The run that opens or closes a fence, and the same with spaces or tabs before it.
_RUN = re.compile(r"(`{3,}|~{3,})")
_INDENTED_RUN = re.compile(r"[ \t]*(`{3,}|~{3,})")
# The list markers a constraint may have besides '- ', and the '*' line that is not one.
_OTHER_MARKER = re.compile(r"(?:[*+]|[0-9]+[.)]) ")
_STAR_BREAK = re.compile(r"\*(?:\s*\*){2,}\s*")
# A title or a value that is still a template's: the whole of it is in brackets.
_PLACEHOLDER = re.compile(r"\s*<[^<>]*>\s*")


def label(item: Item) -> str:
    """Give the item's id inside its own intent: `R3`, `Q1`, `Step 2`."""
    if item.mark is Mark.STEP:
        return f"{item.mark} {item.number}"
    return f"{item.mark}{item.number}"


def qualify(slug: str, ref: str) -> str:
    """Name the intent in a requirement id: `R3` inside `claims` is `claims.R3`."""
    return ref if "." in ref else f"{slug}.{ref}"


def intent_of(id: str) -> str:
    """Give the intent a requirement id names: `v2.1.R3` is in `v2.1`.

    A folder name may hold a dot, and a label never does, so split at the last one.
    """
    return id.rpartition(".")[0]


def split_cells(inner: str) -> tuple[str, ...]:
    """Split what is between a table line's outer pipes into its cells.

    A pipe after a backslash is part of its cell.
    """
    return tuple(cell.strip().replace("\\|", "|") for cell in _CELL.split(inner))


def place(path: str) -> tuple[Kind, str, str | None] | None:
    """Say what a path makes a document: its kind, intent slug and task folder.

    Return None when the path is not a document's.
    """
    match PurePosixPath(path).parts:
        case ("intent", slug, name) if name in _FILES:
            return _FILES[name], slug, None
        case ("intent", slug, "tasks", task, "task.md"):
            return Kind.TASK, slug, task
        case ("intent", slug, "tasks", task, "plan.md"):
            return Kind.PLAN, slug, task
    return None


def frontmatter(
    text: str,
) -> tuple[dict[str, str | tuple[str, ...]], str, tuple[str, ...]]:
    """Split a file into its frontmatter keys, the text after them, and what was wrong.

    Frontmatter is flat on purpose: `key: value` or `key: [a, b]`, nothing nested.
    """
    lines = text.split("\n")
    end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
    if lines[0] != "---" or end is None:
        problem = "the file must start with frontmatter between two '---' lines"
        return {}, text, (problem,)
    meta: dict[str, str | tuple[str, ...]] = {}
    problems = []
    for line in lines[1:end]:
        if not line.strip():
            continue
        found = _KEY.fullmatch(line)
        if found is None:
            problems.append(
                f"'{line}' is not 'key: value'; frontmatter is flat keys with a "
                "plain value or an inline list"
            )
            continue
        key, raw = found[1], found[2].strip()
        if key in meta:
            problems.append(f"'{key}' is given twice")
        if raw.startswith("[") and raw.endswith("]"):
            meta[key] = tuple(p.strip() for p in raw[1:-1].split(",") if p.strip())
        else:
            meta[key] = raw
    return meta, "\n".join(lines[end + 1 :]), tuple(problems)


def fences(
    lines: Sequence[str], *, indented: bool = False
) -> tuple[frozenset[int], str | None]:
    """Give the indices of the lines in a code fence, its opening and closing included.

    Give too the opening run of a fence left open, or None. A fence is closed by a
    run of the same character at least as long as the one that opened it. A run is
    read at the start of a line, or also after spaces or tabs when `indented` is true.
    A run of backticks with another backtick later on its line is inline code: that
    line opens no fence and closes none.
    """
    pattern = _INDENTED_RUN if indented else _RUN
    fenced = set()
    opened: str | None = None
    for index, line in enumerate(lines):
        found = pattern.match(line)
        if found and found[1].startswith("`") and "`" in line[found.end() :]:
            found = None
        if opened is None:
            if found is None:
                continue
            opened = found[1]
        # A run holds one character, so this asks for the same one, as many times.
        elif found is not None and found[1].startswith(opened):
            opened = None
        fenced.add(index)
    return frozenset(fenced), opened


def headings(body: str) -> tuple[tuple[int, Item, tuple[int, ...]], ...]:
    """Find the cited headings in a body, with where each is.

    Each is given as the index of its line in `body.split("\\n")`, the item, and
    the indices of the lines read as its properties.
    """
    lines = body.split("\n")
    found = []
    fenced, _ = fences(lines)
    for index, line in enumerate(lines):
        heading = None if index in fenced else _ITEM.fullmatch(line)
        if heading is None:
            continue
        at = index + 1
        while at < len(lines) and not lines[at].strip():
            at += 1
        props = {}
        repeated = []
        read = []
        while at < len(lines) and (prop := _PROP.fullmatch(lines[at])):
            if prop[1] in props and prop[1] not in repeated:
                repeated.append(prop[1])
            props[prop[1]] = prop[2].strip()
            read.append(at)
            at += 1
        item = Item(
            Mark(heading[1].strip()),
            int(heading[2]),
            heading[3].strip(),
            frozendict(props),
            tuple(repeated),
        )
        found.append((index, item, tuple(read)))
    return tuple(found)


def items(body: str) -> tuple[tuple[Item, ...], tuple[str, ...], frozenset[int]]:
    """Find the cited headings in a body, and the headings that nearly were one.

    Give too the indices, in `body.split("\\n")`, of the lines read as properties.
    """
    lines = body.split("\n")
    fenced, _ = fences(lines)
    found = headings(body)
    cited = {index for index, _, _ in found}
    problems = tuple(
        f"'{line}' looks like a cited heading but is not '### R1: title' (or Q, C, "
        "Step)"
        for index, line in enumerate(lines)
        if index not in fenced and index not in cited and _NEARLY_ITEM.match(line)
    )
    read = frozenset(at for _, _, props in found for at in props)
    return tuple(item for _, item, _ in found), problems, read


def unread_replaces(body: str, read: frozenset[int]) -> tuple[str, ...]:
    """Give the `replaces` lines that were not read as a property.

    `read` holds the indices of the lines that were. A line inside a code fence,
    indented or not, is an example.
    """
    lines = body.split("\n")
    fenced, _ = fences(lines, indented=True)
    return tuple(
        line
        for index, line in enumerate(lines)
        if index not in fenced and index not in read and _REPLACES.match(line)
    )


def sections(body: str) -> frozendict[str, tuple[str, ...]]:
    """Split a body into its `## ` sections: each heading, and the lines under it.

    Blank lines are dropped. A heading inside a code fence is text.
    """
    found: dict[str, list[str]] = {}
    current: list[str] | None = None
    lines = body.split("\n")
    fenced, _ = fences(lines)
    for index, line in enumerate(lines):
        heading = None if index in fenced else _SECTION.fullmatch(line)
        if heading is not None:
            current = found.setdefault(heading[1].strip(), [])
        elif current is not None and line.strip():
            current.append(line)
    return frozendict({name: tuple(lines) for name, lines in found.items()})


def bullets(lines: Sequence[str]) -> tuple[str, ...]:
    """Give the list items among a section's lines, a wrapped item as one line."""
    found: list[str] = []
    for line in lines:
        if line.startswith("- "):
            found.append(line[2:].strip())
        elif found and line.startswith((" ", "\t")):
            found[-1] = f"{found[-1]} {line.strip()}"
    return tuple(found)


def constraint_items(lines: Sequence[str]) -> tuple[str, ...]:
    """Give the list items among a section's lines, whatever marker each one has.

    A '- ' line is an item wherever it is. A '*', '+' or numbered line is one only
    outside a code fence, as `fences` reads it, indented or not. A fence left open
    hides nothing: its opening line and the lines after it are read as outside one.
    """
    fenced, unclosed = fences(lines, indented=True)
    if unclosed is not None:
        # The open fence starts after the longest prefix that leaves none open.
        start = len(lines) - 1
        while fences(lines[:start], indented=True)[1] is not None:
            start -= 1
        fenced = frozenset(index for index in fenced if index < start)
    found: list[str] = []
    for index, line in enumerate(lines):
        if line.startswith("- "):
            found.append(line[2:].strip())
        elif (
            index not in fenced
            and (other := _OTHER_MARKER.match(line))
            and not _STAR_BREAK.fullmatch(line)
        ):
            found.append(line[other.end() :].strip())
        elif found and line.startswith((" ", "\t")):
            found[-1] = f"{found[-1]} {line.strip()}"
    return tuple(found)


def filled(entries: Iterable[str]) -> tuple[str, ...]:
    """Drop the entries that are still a template's `<placeholder>`."""
    return tuple(
        entry
        for entry in entries
        if not (entry.startswith("<") and entry.endswith(">"))
    )


def table_rows(lines: Sequence[str]) -> tuple[tuple[str, ...], ...]:
    """Give the rows of a Markdown table among a section's lines, as cells.

    The header, which is the row above the rule of dashes, is left out.
    """
    rows: list[tuple[str, ...]] = []
    for line in lines:
        text = line.strip()
        if not text.startswith("|"):
            continue
        cells = split_cells(text.strip("|"))
        if all(_RULE.fullmatch(cell) for cell in cells):
            del rows[-1:]
            continue
        rows.append(cells)
    return tuple(rows)


def title(body: str) -> str:
    """Give a document's first heading without its kind; empty when it has none.

    A heading inside a code fence is text.
    """
    lines = body.split("\n")
    fenced, _ = fences(lines)
    for index, line in enumerate(lines):
        if index not in fenced and (found := _TITLE.fullmatch(line)):
            return found[1].strip()
    return ""


def placeholders(
    heading: str,
    cited: Iterable[Item],
    meta: Mapping[str, str | tuple[str, ...]],
) -> tuple[str, ...]:
    """Say which titles and values are still a template's placeholder, and where."""
    written = [("the title", heading)]
    for item in cited:
        written.append((f"the title of {label(item)}", item.title))
        written += [
            (f"'- {key}:' of {label(item)}", value) for key, value in item.props.items()
        ]
    for key, value in meta.items():
        entries = (value,) if isinstance(value, str) else value
        written += [(f"'{key}' in the frontmatter", entry) for entry in entries]
    return tuple(
        f"{where} is still the template's placeholder '{value}': replace it"
        for where, value in written
        if _PLACEHOLDER.fullmatch(value)
    )


def parse(path: str, text: str) -> tuple[Document | None, tuple[Finding, ...]]:
    """Read one document from its path and text, with everything wrong inside it.

    Return no document when the path is not a document's.
    """
    where = place(path)
    if where is None:
        message = (
            "not a document: expected intent/<slug>/intent.md, spec.md, plan.md or "
            "closed.md, or tasks/<task>/task.md or plan.md under it"
        )
        return None, (Finding(path, "place", message),)
    kind, slug, task = where
    meta, body, problems = frontmatter(text)
    findings = [Finding(path, "frontmatter", problem) for problem in problems]

    def wrong(rule: str, message: str) -> None:
        findings.append(Finding(path, rule, message))

    if meta.get("kind") != kind:
        wrong("kind", f"frontmatter must say 'kind: {kind}', as the file's name does")
    allowed = ("kind", *_REQUIRED[kind], *_OPTIONAL[kind])
    for key in _REQUIRED[kind]:
        if key not in meta:
            wrong("frontmatter", f"'{key}' is missing; a {kind} must give it")
    for key, value in list(meta.items()):
        if key not in allowed:
            keys = ", ".join(allowed)
            wrong("frontmatter", f"'{key}' is not a key a {kind} has; they are {keys}")
        elif key in _LISTS and isinstance(value, str):
            meta[key] = (value,)
        elif key not in _LISTS and not isinstance(value, str):
            wrong("frontmatter", f"'{key}' takes one value, not a list")
    _, unclosed = fences(body.split("\n"))
    if unclosed is not None:
        wrong(
            "fence",
            f"the code fence opened with '{unclosed}' is never closed: end it with "
            "a line that starts with the same character, at least as many times",
        )
    found, problems, read = items(body)
    findings += [Finding(path, "heading", problem) for problem in problems]
    for mark in Mark:
        numbers = [item.number for item in found if item.mark is mark]
        if numbers and mark not in _MARKS[kind]:
            wrong("heading", f"a {kind} has no '{mark}' headings")
        elif numbers != list(range(1, len(numbers) + 1)):
            wrong(
                "numbering",
                f"'{mark}' headings must be numbered 1, 2, 3 in order, with none "
                f"repeated or skipped; found {numbers}",
            )
    for item in found:
        for key in item.props:
            if key not in _PROPS[item.mark]:
                known = ", ".join(_PROPS[item.mark])
                wrong(
                    "property",
                    f"{label(item)} has '- {key}:', which is not a property of "
                    f"'{item.mark}'; the properties are {known}",
                )
        if item.mark is Mark.CONCERN and "owner" not in item.props:
            wrong(
                "owner",
                f"{label(item)} names no owner: put '- owner: <who decides>' on the "
                "line under its heading. A line lower down is not read as its owner",
            )
        for key in item.repeated:
            wrong(
                "property",
                f"{label(item)} has '- {key}:' more than once, and only the last "
                f"would count. A heading takes a property once{_ONCE.get(key, '')}",
            )
    if kind is Kind.SPEC:
        for line in unread_replaces(body, read):
            wrong(
                "property",
                f"'{line}' was not read, so it replaces nothing: write "
                "'- replaces: <intent>.R<n>' directly under the requirement's heading",
            )
    parts = sections(body)
    if kind is Kind.PLAN and not filled(bullets(parts.get(FILES, ()))):
        wrong(
            "files",
            f"a plan names the files it changes, so a review can compare the "
            f"change with it: add '## {FILES}' with one '- path' line for each",
        )
    heading = title(body)
    for message in placeholders(heading, found, meta):
        wrong("placeholder", message)
    document = Document(path, kind, slug, task, heading, frozendict(meta), found, parts)
    return document, tuple(findings)


def listed(document: Document, key: str) -> tuple[str, ...]:
    """Give a frontmatter list, empty when the key is absent."""
    value = document.meta.get(key, ())
    return (value,) if isinstance(value, str) else value


def step_delivers(plan: Document, step: Item) -> tuple[str, ...]:
    """Give the requirement ids a plan step delivers, each naming its intent."""
    refs = step.props.get("delivers", "").split(",")
    return tuple(qualify(plan.slug, ref.strip()) for ref in refs if ref.strip())


def step_of(
    documents: Iterable[Document], slug: str, number: str
) -> tuple[Document, Item] | None:
    """Give an intent's plan and its step of a number; None when it has no such."""
    return next(
        (
            (document, item)
            for document in documents
            if document.slug == slug
            and document.kind is Kind.PLAN
            and not document.task
            for item in document.items
            if item.mark is Mark.STEP and str(item.number) == number
        ),
        None,
    )


def of_kind(
    documents: Iterable[Document], kind: Kind, *, own_plan: bool = False
) -> tuple[Document, ...]:
    """Pick the documents of one kind.

    An intent's plan has no task; `own_plan` asks for the tasks' plans instead.
    """
    return tuple(
        d
        for d in documents
        if d.kind is kind
        and (kind is not Kind.PLAN or (d.task is not None) == own_plan)
    )
