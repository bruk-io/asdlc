"""Tasks and intents as they stand now, worked out from documents and from git.

Nothing here is stored. A task is claimed because its branch exists, in review
because that branch has an open pull request that is not a draft, and done
because it was merged, though a merge of its plan alone does not count. An
intent is closed because it has a `closed.md`, and so is each of its tasks that
was not merged.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from asdlc.domain.documents import Document, Kind, listed, of_kind


class State(StrEnum):
    WAITING = "waiting"  # a task it depends on is not done
    READY = "ready"
    CLAIMED = "claimed"
    IN_REVIEW = "in review"
    DONE = "done"
    CLOSED = "closed"  # its intent was closed before it was done


class Stage(StrEnum):
    """How far an intent has got: its last document, then its tasks, unless closed."""

    INTENT = "intent"
    SPEC = "spec"
    PLAN = "plan"
    TASKS = "tasks"
    BUILT = "built"
    CLOSED = "closed"


@dataclass(frozen=True)
class Task:
    id: str  # <slug>/<task>
    slug: str
    name: str
    title: str
    step: str
    size: str
    delivers: tuple[str, ...]
    depends: tuple[str, ...]  # task ids
    branch: str
    has_plan: bool
    state: State
    pull_request: str = ""  # the link of its open pull request; empty with none


@dataclass(frozen=True)
class Pull:
    """An open pull request."""

    branch: str
    number: int
    link: str
    draft: bool


@dataclass(frozen=True)
class Intent:
    slug: str
    title: str
    author: str
    parent: str
    stage: Stage
    tasks: tuple[Task, ...]


_MERGES = (
    re.compile(r"Merge pull request #\d+ from [^/\s]+/(\S+)"),
    re.compile(r"Merge branch '([^']+)'"),
)


def _merged_branch(subject: str) -> str | None:
    """Give the branch a merge commit's subject says it merged; None for none."""
    for pattern in _MERGES:
        if match := pattern.match(subject):
            return match.group(1)
    return None


def _only_the_plan(branch: str, files: Sequence[str]) -> bool:
    """Say whether a merge of a task's branch brought that task's own plan alone.

    The path is matched by its end, on a whole folder name, because the
    documents can be below the top of the repository.
    """
    match branch.split("/"):
        case ["task", slug, name] if len(files) == 1:
            plan = f"intent/{slug}/tasks/{name}/plan.md"
            return f"/{files[0]}".endswith(f"/{plan}")
    return False


def merged_branches(
    merges: Iterable[tuple[str, Sequence[str]]],
) -> frozenset[str]:
    """Read the branches merged into main from its merge commits.

    `merges` pairs the subject of each merge commit with the files it brought in
    or removed. A merge of a task's branch that brought the task's own plan and
    nothing else does not count.
    """
    found = set()
    for subject, files in merges:
        branch = _merged_branch(subject)
        if branch is not None and not _only_the_plan(branch, files):
            found.add(branch)
    return frozenset(found)


def read_past(
    merges: Iterable[tuple[str, Sequence[str]]], spent: frozenset[str]
) -> frozenset[str]:
    """Give the branches that are read as not there, though they can still be.

    Such a branch had a merge that brought its task's plan alone, has no merge
    that counts, and is among `spent`: the branches with no ref, here or on the
    remote, that holds a commit main lacks.
    """
    merges = tuple(merges)
    planned = frozenset(
        branch
        for subject, files in merges
        if (branch := _merged_branch(subject)) and _only_the_plan(branch, files)
    )
    return (planned & spent) - merged_branches(merges)


def branch_of(task_id: str) -> str:
    return f"task/{task_id}"


def _state(
    branch: str,
    blocked: bool,
    closed: bool,
    branches: frozenset[str],
    open_pulls: frozenset[str],
    merged: frozenset[str],
) -> State:
    if branch in merged:
        return State.DONE
    if closed:
        return State.CLOSED
    if branch in open_pulls:
        return State.IN_REVIEW
    if branch in branches:
        return State.CLAIMED
    return State.WAITING if blocked else State.READY


def tasks(
    documents: Sequence[Document],
    *,
    branches: frozenset[str] = frozenset(),
    open_pulls: frozenset[str] = frozenset(),
    merged: frozenset[str] = frozenset(),
    links: Mapping[str, str] | None = None,
) -> tuple[Task, ...]:
    """List every task with its state and the link of its pull request.

    `branches` are the branches that exist, `open_pulls` those with an open pull
    request that is not a draft, and `merged` those merged into main. `links`
    gives the link of each branch's open pull request, draft or not. The caller
    reads all four from git and from GitHub.
    """
    links = links or {}
    own_plans = {(d.slug, d.task) for d in of_kind(documents, Kind.PLAN, own_plan=True)}
    closed = {d.slug for d in of_kind(documents, Kind.CLOSED)}
    found = []
    for document in of_kind(documents, Kind.TASK):
        id = f"{document.slug}/{document.task}"
        depends = tuple(
            f"{document.slug}/{name}" for name in listed(document, "depends")
        )
        blocked = any(branch_of(other) not in merged for other in depends)
        size = document.meta.get("size", "")
        step = document.meta.get("step", "")
        found.append(
            Task(
                id=id,
                slug=document.slug,
                name=document.task or "",
                title=document.title,
                step=step if isinstance(step, str) else "",
                size=size if isinstance(size, str) else "",
                delivers=listed(document, "delivers"),
                depends=depends,
                branch=branch_of(id),
                has_plan=(document.slug, document.task) in own_plans,
                state=_state(
                    branch_of(id),
                    blocked,
                    document.slug in closed,
                    branches,
                    open_pulls,
                    merged,
                ),
                pull_request=links.get(branch_of(id), ""),
            )
        )
    return tuple(found)


def of_intent(slug: str, pulls: Iterable[Pull]) -> tuple[Pull, ...]:
    """Pick the pull requests on the branches that build the intent `slug`."""
    found = []
    for pull in pulls:
        match pull.branch.split("/"):
            case ["intent" | "spec" | "plan" | "tasks" | "change", named]:
                pass
            case ["task", named, _]:
                pass
            case _:
                continue
        if named == slug:
            found.append(pull)
    return tuple(found)


def stated(
    documents: Sequence[Document],
    branches: frozenset[str],
    pulls: Sequence[Pull],
    merges: Iterable[tuple[str, Sequence[str]]],
    spent: frozenset[str],
) -> tuple[Task, ...]:
    """List every task with its state, from what git and GitHub were read to say.

    `branches` are the branches that exist, `pulls` the open pull requests and
    `merges` pairs the subject of each of main's merge commits with its files.
    `spent` are the branches with no ref that holds a commit main lacks: one of
    those that only a plan was merged from is not counted as existing.

    A draft's branch is counted as a branch that exists and not as one with an
    open pull request, so its task reads as claimed. It is counted outright,
    because a clone that has not fetched may not have the branch yet.
    """
    drafts = frozenset(pull.branch for pull in pulls if pull.draft)
    merges = tuple(merges)
    return tasks(
        documents,
        branches=(branches - read_past(merges, spent)) | drafts,
        open_pulls=frozenset(pull.branch for pull in pulls if not pull.draft),
        merged=merged_branches(merges),
        links={pull.branch: pull.link for pull in pulls},
    )


def done(known: Iterable[Task]) -> frozenset[str]:
    """Give the ids of the tasks that are merged."""
    return frozenset(task.id for task in known if task.state is State.DONE)


def changed_intents(
    merges: Iterable[tuple[str, Sequence[str]]], folder: str = "intent/"
) -> frozenset[str]:
    """Give the slugs of the intents whose change is merged.

    `merges` pairs the subject of each of main's merge commits with the files it
    brought in or removed, and `folder` is where the documents are. A change that
    brought only documents, or no file, has built nothing.
    """
    found = set()
    for subject, files in merges:
        if all(file.startswith(folder) for file in files):
            continue
        for branch in merged_branches([(subject, files)]):
            match branch.split("/"):
                case ["change", slug]:
                    found.add(slug)
    return frozenset(found)


def _stage(kinds: set[Kind], mine: Sequence[Task], changed: bool) -> Stage:
    if Kind.CLOSED in kinds:
        return Stage.CLOSED
    if mine and all(task.state is State.DONE for task in mine):
        return Stage.BUILT
    if mine:
        return Stage.TASKS
    if changed:
        return Stage.BUILT
    if Kind.PLAN in kinds:
        return Stage.PLAN
    return Stage.SPEC if Kind.SPEC in kinds else Stage.INTENT


def intents(
    documents: Sequence[Document],
    known: Sequence[Task],
    changed: frozenset[str] = frozenset(),
) -> tuple[Intent, ...]:
    """List every intent with how far it has got and the tasks under it.

    `changed` are the slugs of the intents whose change is merged.
    """
    found = []
    for document in of_kind(documents, Kind.INTENT):
        kinds = {
            d.kind for d in documents if d.slug == document.slug and d.task is None
        }
        mine = tuple(task for task in known if task.slug == document.slug)
        author = document.meta.get("author", "")
        parent = document.meta.get("parent", "")
        found.append(
            Intent(
                slug=document.slug,
                title=document.title,
                author=author if isinstance(author, str) else "",
                parent=parent if isinstance(parent, str) else "",
                stage=_stage(kinds, mine, document.slug in changed),
                tasks=mine,
            )
        )
    return tuple(found)
