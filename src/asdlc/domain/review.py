"""Which pull requests wait for a person to accept a document, and where each stands.

An item is an open pull request against `main` whose branch adds documents. A
person merges it, or sends it back with a reason. Sending back is a comment whose
last line names the commit that was read, so a new commit ends it by itself.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from asdlc.domain.documents import Document, Finding
from asdlc.domain.marks import Span
from asdlc.domain.merge import MAIN

_SENT_BACK = "asdlc: sent back "
_PASSED = frozenset({"success", "neutral", "skipped"})


class Kind(StrEnum):
    """What an item's branch adds, which is also how the branch's name starts."""

    INTENT = "intent"
    SPEC = "spec"
    PLAN = "plan"
    TASKS = "tasks"
    CLOSE = "close"


class State(StrEnum):
    WAITING = "waiting"
    SENT_BACK = "sent back"


@dataclass(frozen=True)
class Opened:
    """An open pull request, as GitHub lists it."""

    branch: str
    number: int
    link: str
    draft: bool
    title: str
    base: str
    commit: str  # the newest on its branch
    fork: bool  # its branch is in another repository


@dataclass(frozen=True)
class Item:
    pull: Opened
    kind: Kind
    intent: str  # the slug its branch names
    state: State


def _adds(branch: str) -> tuple[Kind, str] | None:
    """Say what a branch adds and to which intent; None when it adds no document."""
    match branch.split("/"):
        case [kind, slug] if kind in Kind and slug:
            return Kind(kind), slug
    return None


def reviewed(pulls: Iterable[Opened]) -> tuple[Opened, ...]:
    """Pick the pull requests that are items, the oldest first."""
    return tuple(
        sorted(
            (pull for pull in pulls if pull.base == MAIN and _adds(pull.branch)),
            key=lambda pull: pull.number,
        )
    )


def sending_back(message: str, commit: str) -> str:
    """Word the comment that sends an item back; `sent_back` is what reads it."""
    return f"{message.rstrip()}\n\n{_SENT_BACK}{commit}"


def unclear(message: str | None, back: bool, merged: bool, commit: str | None) -> str:
    """Say why what is asked of an item cannot be done whatever the item is, if so."""
    if merged and (back or message is not None):
        return "--merged goes with neither --message nor --sent-back"
    if merged and not commit:
        return "an item is merged at the commit that was read: give it with --commit"
    if merged:
        return ""
    if commit is not None:
        return "--commit goes with --merged"
    if message is None:
        if back:
            return "an item is sent back with a reason: give it with --message"
        return "nothing to do: give --message, or --merged with --commit"
    return "" if message.strip() else "the message has nothing in it"


def unmerged(newest: str, read: str, blocked: Sequence[str]) -> str:
    """Say why an item is not merged at the commit that was read; empty when it is."""
    if read != newest:
        return f"its branch has moved since {read}, and is at {newest}"
    return ", and ".join(blocked)


def sent_back(commit: str, comments: Iterable[str]) -> bool:
    """Say whether a comment sends an item back at the commit it is at now."""
    return any(
        comment.rstrip().rpartition("\n")[2].rstrip() == f"{_SENT_BACK}{commit}"
        for comment in comments
    )


def items(
    pulls: Iterable[Opened], comments: Mapping[int, Sequence[str]]
) -> tuple[Item, ...]:
    """List the items and where each stands.

    `comments` holds the text of each comment, by the number of its pull request.
    """
    found = []
    for pull in reviewed(pulls):
        if adds := _adds(pull.branch):
            back = sent_back(pull.commit, comments.get(pull.number, ()))
            state = State.SENT_BACK if back else State.WAITING
            found.append(Item(pull, *adds, state))
    return tuple(found)


def stated(item: Item, back: bool) -> Item:
    """Give an item with the state its comments say."""
    return replace(item, state=State.SENT_BACK if back else State.WAITING)


def find(found: Iterable[Item], branch: str) -> Item | None:
    """Pick the item on a branch.

    A fork can have a branch of the same name, and this repository's own is the
    one that is meant.
    """
    on_it = (item for item in found if item.pull.branch == branch)
    return min(on_it, key=lambda item: item.pull.fork, default=None)


@dataclass(frozen=True)
class Check:
    """One check of a commit, as its latest run left it."""

    name: str
    conclusion: str  # GitHub's word, and empty while it has not finished

    @property
    def passed(self) -> bool:
        return self.conclusion in _PASSED


def latest(runs: Iterable[tuple[str, str, int, int]]) -> tuple[Check, ...]:
    """Give each check as its latest run left it, by name.

    A run is `(name, conclusion, when it started, its check suite's id)`. One that
    has not finished is the latest whatever its start, which GitHub can leave out.
    Of two that started together, one that failed is taken.
    """
    newest: dict[str, tuple[tuple[bool, int, bool], Check]] = {}
    for name, conclusion, started, _ in runs:
        check = Check(name, conclusion)
        order = (not conclusion, started, not check.passed)
        if name not in newest or order > newest[name][0]:
            newest[name] = order, check
    return tuple(check for _, (_, check) in sorted(newest.items()))


def blocked(
    draft: bool, clean: bool | None, checks: Iterable[Check]
) -> tuple[str, ...]:
    """Say why an item cannot be merged: each reason, and none when it can be.

    `clean` is whether GitHub says it merges without a conflict, and None while
    GitHub has not worked that out, which is not a yes.
    """
    reasons = []
    if draft:
        reasons.append("it is a draft")
    if clean is None:
        reasons.append(f"GitHub has not said yet whether it conflicts with {MAIN}")
    elif not clean:
        reasons.append(f"it conflicts with {MAIN}")
    for check in checks:
        if not check.conclusion:
            reasons.append(f"the check '{check.name}' has not finished")
        elif not check.passed:
            reasons.append(f"the check '{check.name}' ended as {check.conclusion}")
    return tuple(reasons)


@dataclass(frozen=True)
class Comment:
    author: str
    when: int
    text: str
    link: str


@dataclass(frozen=True)
class Proposed:
    """A document an item adds or revises, as it is at the item's commit."""

    document: Document
    text: str
    spans: tuple[Span, ...]
    change: str  # what differs from the accepted one, and empty for a new one


@dataclass(frozen=True)
class Opening:
    """An item in full: everything a person needs to accept it or send it back."""

    item: Item
    documents: tuple[Proposed, ...]
    others: tuple[str, ...]  # every other file it changes, which nothing here shows
    findings: tuple[Finding, ...]
    checks: tuple[Check, ...]
    comments: tuple[Comment, ...]
    blocked: tuple[str, ...]  # why it cannot be merged
