"""The guard: which files a branch may change, given which documents are on main.

A document is accepted when it is on main, so a branch that builds on a document
waits for that document's merge, and a branch that adds a document changes nothing
else. The branch name says what a branch is for:

    intent/<slug>         adds intent/<slug>/intent.md
    spec/<slug>           adds spec.md; the intent must be on main
    plan/<slug>           adds plan.md; the spec must be on main
    tasks/<slug>          adds the task.md files; the plan must be on main
    task/<slug>/<task>    builds one task; its task.md must be on main
    change/<slug>         builds a small intent, plan.md first; the spec must be on main
    close/<slug>          adds closed.md; the intent must be on main
    archive/<slug>        retires documents on main, moving them out of intent/ or
                          deleting them; it adds none

An intent with `intent/<slug>/closed.md` on main is closed. No branch that builds it
is made or changes any file, and no archive branch changes what is under its folder.

`prerequisite` says what a branch waits for, and is asked when the branch is made.
`rule` says whether a branch may change one file. It is asked before each push and
on the pull request, so the two cannot disagree.

A repository that does not use asdlc is not guarded, and `uses_asdlc` says whether
one does.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum


class Verdict(StrEnum):
    ALLOW = "allow"
    MARK = "mark"  # allowed, and shown at the merge as a change to accepted work
    DENY = "deny"


@dataclass(frozen=True)
class Ruling:
    path: str
    verdict: Verdict
    reason: str


@dataclass(frozen=True)
class PushedRef:
    """One ref a push sends.

    `source` is what is sent, as written. `branch` is the local branch it names,
    the checked-out one for `HEAD` and `@`, or "" when it names none. `destination`
    is the full ref it goes to, or "" for a deletion.
    """

    source: str
    branch: str
    destination: str


@dataclass(frozen=True)
class Judged:
    """One ref to judge: the name to judge under, and what to take the diff of."""

    name: str
    diff: str


_ASDLC_PATH = re.compile(
    r"\.asdlc/.+"
    r"|intent/[^/]+/(?:intent|spec|plan|closed)\.md"
    r"|intent/[^/]+/tasks/[^/]+/task\.md"
)

_WAITS = "Merging it is the approval this branch waits for."


def _document(path: str) -> bool:
    return path.startswith("intent/")


def _allow(path: str) -> Ruling:
    return Ruling(path, Verdict.ALLOW, "")


def _deny(path: str, reason: str) -> Ruling:
    return Ruling(path, Verdict.DENY, reason)


def _adds(
    what: str,
    only: str,
    needs: str | None,
    path: str,
    on_main: frozenset[str],
    fits: bool,
) -> Ruling:
    if needs is not None and needs not in on_main:
        return _deny(path, f"{needs} is not on main yet. {_WAITS}")
    if not fits:
        return _deny(
            path,
            f"this branch adds {what}, so it changes only {only}: the merge then "
            "accepts exactly that and nothing else",
        )
    return _allow(path)


def uses_asdlc(on_main: frozenset[str], held: frozenset[str] | None) -> bool:
    """Say whether a repository uses asdlc.

    `on_main` is the files under `intent/` at main, and any one of them is enough.
    `held` is the paths under `intent/` and `.asdlc/` that commits have held, of
    which only an asdlc document or a file under `.asdlc/` counts. It is None when
    the history could not be read, and the repository then counts as using asdlc,
    so that it is judged and not let through.
    """
    if on_main or held is None:
        return True
    return any(_ASDLC_PATH.fullmatch(path) for path in held)


def reports_missing(named: bool, used: bool) -> bool:
    """Say whether a branch git does not find is reported.

    It is when the branch was `named` on the command line, or when the repository
    uses asdlc. Otherwise it is the current branch with no commits, and it is left
    alone.
    """
    return named or used


def prerequisite(branch: str) -> str | None:
    """Name the document that must be on main before this branch does any work.

    Return None for a branch that waits for nothing: an intent, or a branch the
    loop does not name.
    """
    match branch.split("/"):
        case ["spec", slug] | ["close", slug]:
            return f"intent/{slug}/intent.md"
        case ["plan", slug] | ["change", slug]:
            return f"intent/{slug}/spec.md"
        case ["tasks", slug]:
            return f"intent/{slug}/plan.md"
        case ["task", slug, task]:
            return f"intent/{slug}/tasks/{task}/task.md"
    return None


def closed(slug: str, on_main: frozenset[str]) -> str | None:
    """Say why the intent is closed; None when it is not."""
    document = f"intent/{slug}/closed.md"
    if document not in on_main:
        return None
    return f"{document} is on main, so the intent '{slug}' is closed"


def _closed_to(branch: str, on_main: frozenset[str]) -> str | None:
    """Say why a branch that works on an intent cannot, its intent being closed."""
    match branch.split("/"):
        case ["intent" | "spec" | "plan" | "tasks" | "change" | "close", slug]:
            return closed(slug, on_main)
        case ["task", slug, _]:
            return closed(slug, on_main)
    return None


def plan_branch(slug: str, task: str | None, current: str) -> str:
    """Give the branch a plan is written on, with `current` checked out.

    A small intent's plan is the first commit of its change branch, so there it
    stays. A task's plan is written on the task's own branch from anywhere.
    """
    if task is not None:
        return f"task/{slug}/{task}"
    change = f"change/{slug}"
    return change if current == change else f"plan/{slug}"


def waiting(branch: str, on_main: frozenset[str]) -> str | None:
    """Say why a branch cannot start; None when it can."""
    ended = _closed_to(branch, on_main)
    if ended is not None:
        return ended
    needs = prerequisite(branch)
    if needs is None or needs in on_main:
        return None
    return f"{needs} is not on main yet. {_WAITS}"


def rule(branch: str, path: str, on_main: frozenset[str]) -> Ruling:
    """Decide whether `branch` may change `path`, given the files on main.

    `path` is relative to the repository root.
    """
    ended = _closed_to(branch, on_main)
    if ended is not None:
        return _deny(path, ended)
    match branch.split("/"):
        case ["intent", slug]:
            only = f"intent/{slug}/intent.md"
            return _adds("an intent", only, None, path, on_main, path == only)
        case ["spec", slug]:
            only = f"intent/{slug}/spec.md"
            needs = f"intent/{slug}/intent.md"
            return _adds("a spec", only, needs, path, on_main, path == only)
        case ["plan", slug]:
            only = f"intent/{slug}/plan.md"
            needs = f"intent/{slug}/spec.md"
            return _adds("a plan", only, needs, path, on_main, path == only)
        case ["tasks", slug]:
            only = f"intent/{slug}/tasks/<task>/task.md"
            needs = f"intent/{slug}/plan.md"
            pattern = rf"intent/{re.escape(slug)}/tasks/[^/]+/task\.md"
            fits = re.fullmatch(pattern, path) is not None
            return _adds("an intent's tasks", only, needs, path, on_main, fits)
        case ["task", slug, task]:
            folder = f"intent/{slug}/tasks/{task}/"
            if f"{folder}task.md" not in on_main:
                return _deny(path, f"{folder}task.md is not on main yet. {_WAITS}")
            if not _document(path) or path == f"{folder}plan.md":
                return _allow(path)
            if path in (f"{folder}task.md", f"intent/{slug}/plan.md"):
                return Ruling(
                    path,
                    Verdict.MARK,
                    f"{path} is accepted work, and this task is changing it. That "
                    "is allowed and counted: say why in the pull request",
                )
            return _deny(
                path,
                "a task changes its own plan and, when it must, its intent's plan. "
                f"{path} is another document, and changes on a branch of its own",
            )
        case ["change", slug]:
            needs = f"intent/{slug}/spec.md"
            if needs not in on_main:
                return _deny(path, f"{needs} is not on main yet. {_WAITS}")
            if not _document(path) or path == f"intent/{slug}/plan.md":
                return _allow(path)
            return _deny(
                path,
                f"a change adds its plan and its code. {path} is another document, "
                "and changes on a branch of its own",
            )
        case ["close", slug]:
            only = f"intent/{slug}/closed.md"
            needs = f"intent/{slug}/intent.md"
            return _adds("a closing", only, needs, path, on_main, path == only)
        case ["archive", *_]:
            if not _document(path):
                return _allow(path)
            match path.split("/"):
                case ["intent", slug, _, *_] if reason := closed(slug, on_main):
                    return _deny(path, f"{reason}: its documents stay as they are")
            if path in on_main:
                return Ruling(
                    path,
                    Verdict.MARK,
                    f"{path} is accepted work, and this branch archives it. That is "
                    "allowed and counted: say why in the pull request",
                )
            return _deny(
                path,
                f"an archive branch retires documents that are on main. {path} is "
                "not, so it is added on a branch named for what it adds",
            )
    if _document(path) and any(_document(known) for known in on_main):
        return _deny(
            path,
            "documents change on a branch named for what it adds: intent/<slug>, "
            "spec/<slug>, plan/<slug> or tasks/<slug>, or close/<slug> to end an "
            "intent, or archive/<slug> to retire them. The branch "
            f"'{branch}' is none of them",
        )
    return _allow(path)


def guard(
    branch: str, paths: Iterable[str], on_main: frozenset[str]
) -> tuple[Ruling, ...]:
    """List every path a branch should not change freely: the denials and the marks."""
    rulings = (rule(branch, path, on_main) for path in paths)
    return tuple(ruling for ruling in rulings if ruling.verdict is not Verdict.ALLOW)


def judged(refs: tuple[PushedRef, ...]) -> tuple[Judged, ...]:
    """List what to judge of the refs a push sends, each for `guard`.

    Only a ref that goes under `refs/heads` is judged, under its name there. One
    that goes to `main` is judged under the name of the local branch sent, and as
    `main` when it names none.
    """
    found: list[Judged] = []
    for ref in refs:
        if not ref.destination.startswith("refs/heads/"):
            continue
        name = ref.destination.removeprefix("refs/heads/")
        if name == "main":
            name = ref.branch or name
        found.append(Judged(name, ref.source))
    return tuple(found)


def undiffed(branch: str, ref: str, said: str) -> str:
    """Say that what a branch changed could not be worked out, with git's words."""
    reason = f"could not work out what '{branch}' changes against {ref}"
    return f"{reason}: {said}" if said else f"{reason}: git printed nothing"
