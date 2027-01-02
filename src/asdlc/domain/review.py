"""Which pull requests wait for a person to accept a document, and where each stands.

An item is an open pull request against `main` whose branch adds documents. A
person merges it, or sends it back with a reason. Sending back is a comment whose
last line names the commit that was read, so a new commit ends it by itself.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from asdlc.domain.merge import MAIN

_SENT_BACK = "asdlc: sent back "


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


def unclear(message: str | None, back: bool) -> str:
    """Say why what is asked of an item cannot be done whatever the item is, if so."""
    if message is None:
        if back:
            return "an item is sent back with a reason: give it with --message"
        return "nothing to do: give --message"
    return "" if message.strip() else "the message has nothing in it"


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


def find(found: Iterable[Item], branch: str) -> Item | None:
    """Pick the item on a branch.

    A fork can have a branch of the same name, and this repository's own is the
    one that is meant.
    """
    on_it = (item for item in found if item.pull.branch == branch)
    return min(on_it, key=lambda item: item.pull.fork, default=None)
