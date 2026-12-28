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
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import NamedTuple

from asdlc.domain.shell import PushWords, read_push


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

    `source` is what is sent: the full ref of a local branch, however it was
    written, so that a tag of the same name is not read in its place, and
    otherwise the source as written, `HEAD` and `@` among them. `branch` is the
    local branch it names, the checked-out one for `HEAD` and `@`, or "" when it
    names none. `destination` is the full ref it goes to, or "" for a deletion.
    """

    source: str
    branch: str
    destination: str


@dataclass(frozen=True)
class PushFacts:
    """What the words of a push do not say, as read from the repository.

    A remote is keyed by its name and a branch by its short name. A key that is
    not set is left out, and an unset `push.default` or `remote.pushDefault` is "".
    """

    current: str  # the checked-out branch, or "" on a detached HEAD
    branches: frozenset[str] = frozenset()  # the local branches
    tags: frozenset[str] = frozenset()  # the local tags
    only_remote: str = ""  # the remote's name when there is exactly one
    # Each remote's branches, as its remote-tracking refs.
    remote_branches: Mapping[str, frozenset[str]] = field(default_factory=dict)
    remote_push: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    push_default: str = ""  # `push.default`
    remote_push_default: str = ""  # `remote.pushDefault`
    branch_push_remote: Mapping[str, str] = field(default_factory=dict)
    branch_remote: Mapping[str, str] = field(default_factory=dict)
    branch_merge: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Copy each mapping, so that a record that was read cannot be changed."""
        for name in (
            "remote_branches",
            "remote_push",
            "branch_push_remote",
            "branch_remote",
            "branch_merge",
        ):
            object.__setattr__(self, name, frozendict(getattr(self, name)))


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


_HEADS = "refs/heads/"
_HEAD_NAMES = ("HEAD", "@")


def _remote(words: PushWords, facts: PushFacts) -> str:
    """Name the remote a push goes to, as git chooses it."""
    return (
        words.remote
        or facts.branch_push_remote.get(facts.current)
        or facts.remote_push_default
        or facts.branch_remote.get(facts.current)
        or facts.only_remote
        or "origin"
    )


def _local_branch(source: str, facts: PushFacts) -> str:
    """Give the local branch a source names, or "" when it names none."""
    if source in _HEAD_NAMES:
        return facts.current
    for prefix in ("", "heads/", _HEADS):
        name = source.removeprefix(prefix)
        if source.startswith(prefix) and name in facts.branches:
            return name
    return ""


def _is_tag(source: str, facts: PushFacts) -> bool:
    if source.startswith("refs/tags/"):
        return True
    return source.removeprefix("tags/") in facts.tags


def _qualified(destination: str, source: str, remote: str, facts: PushFacts) -> str:
    """Make a destination written after `:` a full ref, as git does."""
    if destination.startswith("refs/"):
        return destination
    name = destination.removeprefix("heads/")
    if name in facts.remote_branches.get(remote, frozenset()):
        return _HEADS + name
    if not _local_branch(source, facts) and _is_tag(source, facts):
        return f"refs/tags/{destination}"
    return _HEADS + destination


def _to_itself(source: str, branch: str) -> PushedRef:
    return PushedRef(source, branch, _HEADS + branch)


def _current(source: str, facts: PushFacts) -> tuple[PushedRef, ...]:
    """Send the checked-out branch to the same name; nothing on a detached HEAD."""
    return (_to_itself(source, facts.current),) if facts.current else ()


def _to_upstream(source: str, branch: str, remote: str, facts: PushFacts) -> PushedRef:
    """Send a branch to its upstream's name, or to its own when it has none."""
    merge = facts.branch_merge.get(branch)
    if not merge:
        return _to_itself(source, branch)
    return PushedRef(source, branch, _qualified(merge, source, remote, facts))


def _matched(pattern: str, name: str) -> str | None:
    """Give what the `*` of a pattern stands for in a name; None when no match."""
    before, _, after = pattern.partition("*")
    fits = len(name) >= len(before) + len(after)
    if not (fits and name.startswith(before) and name.endswith(after)):
        return None
    return name[len(before) : len(name) - len(after)]


def _matching(remote: str, facts: PushFacts) -> tuple[PushedRef, ...]:
    """Send each local branch the remote also has."""
    both = facts.branches & facts.remote_branches.get(remote, frozenset())
    return tuple(_to_itself(branch, branch) for branch in sorted(both))


def _each_matched(
    source: str, destination: str, facts: PushFacts
) -> tuple[PushedRef, ...]:
    """Send each local branch a `*` pattern matches."""
    found: list[PushedRef] = []
    for branch in sorted(facts.branches):
        middle = _matched(source, _HEADS + branch)
        if middle is not None:
            to = destination.replace("*", middle, 1)
            found.append(PushedRef(_HEADS + branch, branch, to))
    return tuple(found)


def _mapped(branch: str, remote: str, facts: PushFacts) -> str | None:
    """Give where `remote.<name>.push` maps a branch written by its name.

    As git does, a value maps it only when its source is the full ref, or a
    pattern that matches the full ref, and it has a destination.
    """
    ref = _HEADS + branch
    for value in facts.remote_push.get(remote, ()):
        source, _, destination = value.removeprefix("+").rpartition(":")
        if not source or not destination:
            continue
        if source == ref:
            return destination
        if "*" in source and (middle := _matched(source, ref)) is not None:
            return destination.replace("*", middle, 1)
    return None


def _of_refspec(
    refspec: str, remote: str, facts: PushFacts, written: bool
) -> tuple[PushedRef, ...]:
    """Give what one refspec sends.

    It is `written` on the line, or else a value of `remote.<name>.push`, which
    maps no branch a second time. A leading `+` forces the push and is no part
    of a name. One written with a `+` and no `:` goes to the same name, as git
    maps only a refspec that is a local branch's name, `+` and all.
    """
    forced = refspec.startswith("+")
    refspec = refspec.removeprefix("+")
    if refspec.startswith("^"):  # it only leaves refs out
        return ()
    if refspec == ":":
        return _matching(remote, facts)
    source, colon, destination = refspec.rpartition(":")
    if not colon:
        source, destination = refspec, ""
    if "*" in source:
        return _each_matched(source, destination or source, facts)
    if colon:
        if not source or not destination:  # a deletion, or git refuses it
            return ()
        to = _qualified(destination, source, remote, facts)
        return (PushedRef(source, _local_branch(source, facts), to),)
    if source in _HEAD_NAMES:
        return _current(source, facts)
    branch = _local_branch(source, facts)
    if not branch:
        if _is_tag(source, facts):
            return ()
        # Kept, so that its diff fails or git's own reading of it is judged.
        to = source if source.startswith("refs/") else _HEADS + source
        return (PushedRef(source, "", to),)
    if written and not forced:
        mapped = _mapped(branch, remote, facts)
        if mapped is not None:
            to = _qualified(mapped, source, remote, facts)
            return (PushedRef(source, branch, to),)
        if facts.push_default in ("upstream", "tracking"):
            return (_to_upstream(source, branch, remote, facts),)
    return (_to_itself(source, branch),)


def _by_default(remote: str, facts: PushFacts) -> tuple[PushedRef, ...]:
    """Give what `push.default` sends for a push with no refspec."""
    if facts.push_default == "matching":
        return _matching(remote, facts)
    if facts.push_default == "nothing" or not facts.current:
        return ()
    if facts.push_default in ("upstream", "tracking"):
        return (_to_upstream(facts.current, facts.current, remote, facts),)
    return _current(facts.current, facts)


def _by_full_ref(ref: PushedRef) -> PushedRef:
    """Name the branch a ref sends by its full ref, which no tag can shadow.

    `HEAD` and `@` stay: git reads neither as a tag or a branch.
    """
    if not ref.branch or ref.source in _HEAD_NAMES:
        return ref
    return replace(ref, source=_HEADS + ref.branch)


def sent(words: PushWords, facts: PushFacts) -> tuple[PushedRef, ...]:
    """List the refs a push sends, by git's rules, for `judged`.

    A deletion and a tag sent under its own name move no branch, and are left
    out.
    """
    return tuple(_by_full_ref(ref) for ref in _as_written(words, facts))


def _as_written(words: PushWords, facts: PushFacts) -> tuple[PushedRef, ...]:
    """Give the refs of `sent`, each source as the push or its settings name it."""
    if words.delete:
        return ()
    if words.every_branch:
        return tuple(_to_itself(name, name) for name in sorted(facts.branches))
    remote = _remote(words, facts)
    refspecs, written = words.refspecs, True
    if not refspecs:
        if words.tags:
            return ()
        refspecs, written = facts.remote_push.get(remote, ()), False
        if not refspecs:
            return _by_default(remote, facts)
    return tuple(
        ref
        for refspec in refspecs
        for ref in _of_refspec(refspec, remote, facts, written)
    )


def named_by_git(
    local_ref: str, commit: str, destination: str, current: str
) -> PushedRef:
    """Give the ref that git names to its `pre-push` hook, for `judged`.

    The local ref is a local branch when it is under `refs/heads`, or is `HEAD` or
    `@` with a branch checked out, `current`. What is sent, and so what the diff
    is taken of, is the `commit`. `destination` is "" for a deletion.
    """
    if local_ref in _HEAD_NAMES:
        branch = current
    elif local_ref.startswith(_HEADS):
        branch = local_ref.removeprefix(_HEADS)
    else:
        branch = ""
    return PushedRef(commit, branch, destination)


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


def judged_push(
    words: Sequence[str] | None, facts: PushFacts, fed: bool = False
) -> tuple[Judged, ...]:
    """List what to judge of one push, as the hook before Claude's push reads it.

    `words` are those after `push`. A push whose words are not known, `None`, is
    judged as the checked-out branch on what `HEAD` holds. So, beside what its
    words name, is a push with a `$` or a backtick in a word: the shell may make
    another word of it than the one read here. So too is one `fed` words by
    `xargs`, which are not on the line.
    """
    checked_out = Judged(facts.current, "HEAD")
    if words is None:
        return (checked_out,)
    found = judged(sent(read_push(words), facts))
    if fed or any("$" in word or "`" in word for word in words):
        return (*found, checked_out)
    return found


class Cause(NamedTuple):
    """What keeps the words of a push from saying what it sends."""

    name: str  # the word that holds the expansion, or the switching command
    switch: bool  # it is a switching command


def _names_what_it_sends(words: Sequence[str] | None) -> bool:
    """Say whether a push names what it sends whatever branch is checked out."""
    if words is None:
        return False
    push = read_push(words)
    if not push.refspecs:
        return push.tags or push.every_branch
    sources = (spec.removeprefix("+") for spec in push.refspecs)
    return not any(
        (source.rpartition(":")[0] if ":" in source else source) in _HEAD_NAMES
        for source in sources
    )


def unsaid(
    words: Sequence[str] | None,
    expansion: str,
    repository: str | None,
    switches: Iterable[tuple[str, str | None]],
) -> Cause | None:
    """Say why a push is refused for what its words do not say; None when it is not.

    `words` are those after `push`, or None when they are not known, and
    `expansion` is the first of them that the shell would expand, or "".
    `repository` is the one the push runs in, and `switches` are the switching
    commands before it, each with its repository. A repository that cannot be
    told is None, and may be any.
    """
    if expansion:
        return Cause(expansion, False)
    if _names_what_it_sends(words):
        return None
    for command, other in switches:
        if repository is None or other is None or other == repository:
            return Cause(command, True)
    return None


def undiffed(branch: str, ref: str, said: str) -> str:
    """Say that what a branch changed could not be worked out, with git's words."""
    reason = f"could not work out what '{branch}' changes against {ref}"
    return f"{reason}: {said}" if said else f"{reason}: git printed nothing"


@dataclass(frozen=True)
class Diffed:
    """One ref of a push, with what its diff since main gave."""

    name: str  # the name it is judged under
    diff: str  # what the diff was taken of
    changed: tuple[str, ...]
    said: str | None  # what git printed when the diff failed, and None when not


@dataclass(frozen=True)
class Pushed:
    """What was read of one push of a line.

    `cause` is why its words do not say what it sends. `ref` is what stands for
    main in its repository, and `on_main` the documents there.
    """

    ref: str = ""
    on_main: frozenset[str] = frozenset()
    cause: Cause | None = None
    diffs: tuple[Diffed, ...] = ()


class Lost(NamedTuple):
    """A push whose folder could not be worked out."""

    written: str  # the folder as the line has it
    cause: Cause | None  # why its words do not say what it sends either


@dataclass(frozen=True)
class Refusals:
    """What a line that pushes is refused for; false when it is not refused.

    `folder` is the folder as written when it could not be worked out, and None
    when every folder could.
    """

    folder: str | None = None
    denied: tuple[tuple[str, tuple[Ruling, ...]], ...] = ()
    unread: tuple[tuple[str, str], ...] = ()
    causes: tuple[Cause, ...] = ()

    def __bool__(self) -> bool:
        return self.folder is not None or bool(
            self.denied or self.unread or self.causes
        )


def refusals(lost: Sequence[Lost], pushed: Iterable[Pushed]) -> Refusals:
    """Gather everything a line is refused for: a hook writes one answer at most.

    A folder that could not be worked out refuses the whole line, and `pushed` is
    then not read. A push with a cause is refused for it and not judged. Two
    readings of a push give one refusal, and the order is the line's.
    """
    if lost:
        # A switch before such a push is named too: both have to be put right.
        why = dict.fromkeys(one.cause for one in lost if one.cause)
        return Refusals(folder=lost[0].written, causes=tuple(why))
    denied: dict[tuple[str, tuple[Ruling, ...]], None] = {}
    unread: dict[tuple[str, str], None] = {}
    causes: dict[Cause, None] = {}
    for push in pushed:
        if push.cause:
            causes[push.cause] = None
            continue
        for one in push.diffs:
            if one.said is not None:
                unread[one.diff, undiffed(one.name, push.ref, one.said)] = None
                continue
            found = guard(one.name, one.changed, push.on_main)
            rulings = tuple(r for r in found if r.verdict is Verdict.DENY)
            if rulings:
                denied[one.name, rulings] = None
    return Refusals(denied=tuple(denied), unread=tuple(unread), causes=tuple(causes))


@dataclass(frozen=True)
class Stopping:
    """What `task stop` may push: why not, or the files the guard marks."""

    refused: str = ""
    denied: tuple[Ruling, ...] = ()
    marks: tuple[str, ...] = ()


def stopping(
    branch: str,
    ref: str,
    changed: Sequence[str],
    said: str | None,
    on_main: frozenset[str],
) -> Stopping:
    """Refuse a branch that changes nothing, a file the guard denies, or no diff.

    `said` is what git printed when the diff against `ref` failed.
    """
    if said is not None:
        return Stopping(undiffed(branch, ref, said))
    if not changed:
        return Stopping(f"'{branch}' changes no file, so there is nothing to stop")
    found = guard(branch, changed, on_main)
    denied = tuple(ruling for ruling in found if ruling.verdict is Verdict.DENY)
    if denied:
        why = f"the guard denies what '{branch}' changes, so it is not pushed"
        return Stopping(why, denied)
    return Stopping(marks=tuple(r.path for r in found if r.verdict is Verdict.MARK))
