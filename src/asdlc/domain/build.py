"""Building a task: what a start reads, what it decides, and what a start left.

Nothing here touches git or GitHub. The facts are handed over as plain data,
once, in a `Found`. The functions here decide from it, and whoever called them
does what they answer. A start, a resume and a stop read the same facts, and each has
one function that decides: `start`, `resume` and `stop`.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from asdlc.domain.documents import Document
from asdlc.domain.lint import library, unreadable_of
from asdlc.domain.tasks import (
    Pull,
    State,
    Task,
    branch_of,
    read_past,
    stated,
)

CHECKS = ".asdlc/checks"

# GitHub refuses a comment over 65,536 characters. The comment `task stop` adds
# is held to ROOM, so the two limits below fit inside it with its outputs cut.
ROOM = 60_000
MESSAGE_LIMIT = 10_000  # characters of `--message`
COMMIT_LIMIT = 2_000  # characters of a commit message the comment quotes


@dataclass(frozen=True)
class Commit:
    """A commit, with the files it changed."""

    id: str
    subject: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class Found:
    """What a start or a resume reads before it decides, as plain data.

    It is read once, after the fetch. "The remote" is `origin`, as it was last
    fetched.
    """

    remote: bool  # the repository has a remote
    main: bool  # and the remote has a main
    pulls: tuple[Pull, ...] | None  # the open pull requests; None: not listed
    checks: str | None  # the checks file on the remote's main; None: no file
    uncommitted: tuple[str, ...]  # the paths with a change that is not committed
    unreadable: str | None  # what git said when it could not list them
    texts: tuple[tuple[str, str], ...]  # the documents on the remote's main
    # `(path, reason)` for each document there that could not be read.
    unreadable_documents: tuple[tuple[str, str], ...]
    branches: frozenset[str]  # the remote's branches
    # `(subject, files)` for each merge on the remote's main.
    merges: tuple[tuple[str, tuple[str, ...]], ...]
    # The branches with no ref, here or on the remote, holding a commit that the
    # remote's main lacks.
    spent: frozenset[str]
    tip: str | None  # the commit the remote's branch for the task was read at
    cut: bool  # the task's task.md is in the checkout, or on the remote's tasks/<slug>
    on: str  # the branch the checkout is on; empty when it is on none
    held: Mapping[str, str]  # each branch another worktree holds, and its folder
    # A local branch of the task's name: the commits it has and the remote's
    # main lacks. None when there is no such branch.
    left: tuple[Commit, ...] | None
    left_merge: bool  # the local branch holds a merge commit the remote's main lacks
    stale: bool  # there is a local branch, and the remote's main has a commit it lacks
    # What a resume decides from, and a start does not.
    behind: bool  # the remote's branch for the task has a commit the local one lacks
    merging: bool  # a merge is in progress in the checkout
    conflicts: tuple[str, ...]  # the files that merge has left in conflict

    def __post_init__(self) -> None:
        """Copy `held`, so that what was read cannot be changed."""
        object.__setattr__(self, "held", frozendict(self.held))


class Stop(StrEnum):
    """Why a command stops before it has made anything."""

    REFUSED = "refused"  # it could tell it should not, or could not finish
    NO_TASK = "no task"  # the target matched nothing
    NO_MAIN = "no main"  # there is no main to start from


@dataclass(frozen=True)
class Refused:
    """A start or a resume that is not made, and the reason to give.

    `files` are the files a merge in progress has left in conflict. The command
    prints them, because resolving them is what comes next.
    """

    reason: str
    stop: Stop = Stop.REFUSED
    files: tuple[str, ...] = ()


@dataclass(frozen=True)
class Start:
    """What a start does, once nothing stands in its way."""

    task: Task
    reuse: bool  # switch to the branch a start that was cut short left
    started: bool  # the branch is used with the start commit it has already
    stale: bool  # that branch is behind main: put it at main's commit first
    expected: str  # the commit a kept branch was read at; empty: the push makes it


def uncreated(said: str) -> bool:
    """Say whether git wrote that it could not create a file or a symbolic link.

    `git switch` says so and still exits 0, so the message is what tells. The
    words are git's own in the C locale.
    """
    return any(f"unable to create {kind}" in said for kind in ("file", "symlink"))


def failed_merge(
    branch: str, printed: str, paths: Sequence[str], said: str | None
) -> str:
    """Say why a resume's merge failed with none left in progress, and what it left.

    `printed` is what git wrote as the merge failed, in the C locale, and it
    chooses the reason. `paths` are those git reports uncommitted afterwards.
    `said` is None when git reported them, and otherwise what it printed when it
    could not.
    """
    theirs = f"the remote's '{branch}' into the local branch"
    folders = ("cannot create directory at", "cannot create submodule directory")
    if uncreated(printed):
        reason = f"git could not create a file as it merged {theirs}"
    elif any(words in printed for words in folders):
        reason = f"git could not create a folder as it merged {theirs}"
    elif "Committer identity unknown" in printed:
        reason = (
            "git does not know who is committing, so it did not merge "
            f"{theirs}. Set user.name and user.email"
        )
    else:
        reason = f"git would not merge {theirs}. What stopped it is what git said"
    reason += ". The pull request is left a draft"
    if said is not None:
        return f"{reason}. git could not say what is left uncommitted: {said}"
    if not paths:
        return f"{reason}, and nothing is left uncommitted"
    listed = "".join(f"\n  {path}" for path in paths)
    return f"{reason}, and these are left uncommitted:{listed}"


@dataclass(frozen=True)
class Fault:
    """A commit on a task's branch that breaks a rule `task stop` holds it to."""

    commit: Commit
    rule: str  # reads after the commit's name


@dataclass(frozen=True)
class Stoppable:
    """What `task stop` goes on with, once nothing stands in its way."""

    task: Task
    pull: Pull  # the task's open pull request
    checks: tuple[str, ...]  # the command lines to run, from the remote's main


class Outcome(StrEnum):
    """What `task stop` makes of a pull request."""

    READY = "ready"
    DRAFT = "draft"


@dataclass(frozen=True)
class Resume:
    """What a resume does, once nothing stands in its way."""

    task: Task
    reuse: bool  # the clone has a local branch for the task; False: this run makes it
    replace: bool  # put the local branch at the remote's commit, and merge nothing
    pull: Pull | None  # the task's open pull request; None: a draft is opened
    merge: bool  # merge the remote's branch into the local one


def _lands(refspec: str, branch: str) -> bool:
    """Say whether a fetch refspec brings a branch to `origin/<branch>`."""
    source, _, destination = refspec.removeprefix("+").partition(":")
    for name in (f"refs/heads/{branch}", branch):
        before, star, after = source.partition("*")
        if not star:
            matched = name == source
        else:
            matched = (
                len(name) >= len(before) + len(after)
                and name.startswith(before)
                and name.endswith(after)
            )
        if not matched:
            continue
        middle = name[len(before) : len(name) - len(after)] if star else ""
        if destination.replace("*", middle) == f"refs/remotes/origin/{branch}":
            return True
    return False


def _excluded(refspec: str, branch: str) -> bool:
    """Say whether a negative refspec, `^<source>`, takes a branch back."""
    before, star, after = refspec.removeprefix("^").partition("*")
    return any(
        name.startswith(before) and name.endswith(after) if star else name == before
        for name in (f"refs/heads/{branch}", branch)
    )


def uncovered(branches: Iterable[str], refspecs: Sequence[str]) -> tuple[str, ...]:
    """Give the `task/` branches that no fetch refspec covers, in order.

    `branches` are those under `refs/remotes/origin/`. A pruning fetch does not
    look after the ref of a branch that is not covered.
    """
    negative = [one for one in refspecs if one.startswith("^")]
    positive = [one for one in refspecs if not one.startswith("^")]
    return tuple(
        branch
        for branch in sorted(branches)
        if branch.startswith("task/")
        and (
            any(_excluded(one, branch) for one in negative)
            or not any(_lands(one, branch) for one in positive)
        )
    )


def start_subject(id: str) -> str:
    """Give the subject of the empty commit that records when a task was started."""
    return f"Start task {id}"


def check_lines(text: str | None) -> tuple[str, ...]:
    """Give the command lines of a checks file, in order.

    A line that is empty or starts with `#` is no command line. A file with
    none counts as missing, and so does no file at all.
    """
    lines = (line.strip() for line in (text or "").splitlines())
    return tuple(line for line in lines if line and not line.startswith("#"))


def answer(porcelain: str, branch: str) -> str:
    """Give the one character a push answered for a branch; empty with no answer.

    `porcelain` is what `git push --porcelain` printed. `*` is a branch the
    push made, `=` one that was there already with this commit, and `!` a push
    the remote refused.
    """
    for line in porcelain.splitlines():
        flag, _, rest = line.partition("\t")
        pushed_to = rest.partition("\t")[0].rpartition(":")[2]
        if pushed_to == f"refs/heads/{branch}":
            return flag
    return ""


def claimed(porcelain: str, branch: str, expected: str = "") -> bool:
    """Say whether a push claimed the task.

    With no `expected` commit, only a push that made the branch is a claim.
    With one, the push was to move a kept branch from that commit, and only a
    fast-forward is. A branch that was there already with the new commit, and a
    push the remote refused, claimed nothing.
    """
    return answer(porcelain, branch) == (" " if expected else "*")


def lost_claim(
    id: str, flag: str, pulls: Sequence[Pull], held: str | None, expected: str = ""
) -> str:
    """Say why a start whose push claimed nothing is not a start.

    `flag` is what the push answered for the branch. `pulls` are the open pull
    requests, read after the push: when another start made the branch first,
    the reason gives that start's pull request. `held` is what the remote,
    asked after the push, has the branch at: a commit, `""` for no such branch,
    or None when it could not be asked. `expected` is the commit the push was to
    move a kept branch from, empty when it was to make the branch. A refused
    push of a branch the remote now has at any other commit lost to another
    start.
    """
    branch = branch_of(id)
    if flag not in ("=", "!"):
        return f"the push did not make '{branch}' on the remote, so {id} is not started"
    refused = f"the remote refused the push of '{branch}', so {id} is not started"
    if flag == "!" and held in ("", expected):
        return refused
    if flag == "!" and held is None:
        return (
            f"{refused}. The remote could not be asked about the branch, so it "
            "could not be checked whether another start claimed the task"
        )
    how = "the remote had the branch already" if flag == "=" else "the remote refused"
    link = next((pull.link for pull in pulls if pull.branch == branch), "")
    theirs = f"Its pull request: {link}" if link else "It has no pull request yet"
    return f"another start claimed {id} first, and {how} this one's push. {theirs}"


def unopened(id: str, deleted: bool) -> str:
    """Say what became of a start whose pull request could not be opened.

    `deleted` says the branch was taken off the remote again.
    """
    branch = branch_of(id)
    if deleted:
        return (
            f"the pull request for '{branch}' could not be opened, so the start "
            f"is undone: the branch is off the remote again, and {id} is not started"
        )
    return (
        f"the pull request for '{branch}' could not be opened, and the branch "
        "could not be deleted from the remote, so it is left there. "
        f"`asdlc task start --resume {id}` finishes the start"
    )


def leftover(commits: Sequence[Commit], id: str) -> bool:
    """Say whether a local branch is what a start that was cut short left.

    `commits` are those the branch has and the remote's main lacks. It is a
    leftover when it holds none, or the task's start commit and nothing else.
    """
    return not commits or (len(commits) == 1 and has_start(commits, id))


def has_start(commits: Sequence[Commit], id: str) -> bool:
    """Say whether a branch's first commit is the task's empty start commit."""
    first = commits[0] if commits else None
    return first is not None and first.subject == start_subject(id) and not first.files


def unmerged(
    branch: str, files: Sequence[str], *, found: bool, source: str = ""
) -> str:
    """Say what is to be done about a merge on a task's branch that is not committed.

    `files` are those still in conflict. `found` says the merge was in progress
    when the command was run, and is not one the command has just made. `source`
    names what that one merged, and is the remote's branch for the task when not
    given.
    """
    what = (
        f"a merge is in progress on '{branch}'"
        if found
        else f"{source or f"the remote's '{branch}'"} did not merge into the "
        "local branch cleanly"
    )
    if not files:
        return (
            f"{what}, and no file is left in conflict. Commit the merge, then "
            "run this again"
        )
    return (
        f"{what}, and {len(files)} file(s) are in conflict. Resolve them, "
        "commit the merge, then run this again"
    )


def _not_started(id: str) -> str:
    return (
        f"it is not started: its branch '{branch_of(id)}' is not on the remote. "
        f"Start it: asdlc task start {id}"
    )


def _plan_alone(id: str) -> str:
    return (
        f"it is not started: only its plan was merged from '{branch_of(id)}', and "
        f"the branch holds nothing that main lacks. Start it: asdlc task start {id}"
    )


def _held_up(task: Task, known: Sequence[Task]) -> str:
    states = {other.id: other.state for other in known}
    waited = [id for id in task.depends if states.get(id) is not State.DONE]
    verb = "is" if len(waited) == 1 else "are"
    return f"it is waiting for {', '.join(waited)}, which {verb} not done"


def refusal(
    id: str,
    known: Sequence[Task],
    *,
    on: str = "",
    held: Mapping[str, str] | None = None,
    resume: bool = False,
    past: frozenset[str] = frozenset(),
) -> str | None:
    """Say why a task cannot be started; None when it can.

    `known` are the tasks on the remote's main, with their states as the remote
    alone gives them. A task that is not among them is one whose `task.md` is
    not merged yet: the caller has already found it somewhere. `on` is the
    branch the checkout is on. `held` gives the folder of the worktree for each
    branch another worktree of the clone has checked out. `past` are the
    branches that only a plan was merged from, which are read as not there.

    With `resume` the question is whether a started task can be picked up. What
    the checkout and the worktrees refuse is the same. A task that is claimed
    or in review can be, one whose branch is not on the remote was never
    started, and one that is done has nothing left to pick up.

    The reason reads after "cannot start <id>: ", or "cannot resume <id>: ".
    """
    branch = branch_of(id)
    here = next((task for task in known if task.branch == on and task.id != id), None)
    if here is not None and here.state is State.CLAIMED:
        return (
            f"this checkout is on '{on}', where {here.id} is being built. "
            "Switch to another branch first, or start this task in another worktree"
        )
    if held and branch in held:
        return (
            f"its branch '{branch}' is checked out in another worktree: {held[branch]}"
        )
    task = next((task for task in known if task.id == id), None)
    if task is None:
        slug = id.split("/")[0]
        return f"it is not on main yet. It waits for the merge of 'tasks/{slug}'"
    if task.state is State.CLOSED:
        return f"its intent '{task.slug}' is closed"
    if resume:
        if task.state is State.DONE:
            return "it is done: its branch was merged"
        started = task.state in (State.CLAIMED, State.IN_REVIEW)
        if started:
            return None
        return _plan_alone(id) if branch in past else _not_started(id)
    if task.state is State.WAITING:
        return _held_up(task, known)
    if task.state in (State.CLAIMED, State.IN_REVIEW):
        if task.pull_request:
            return f"it is {task.state}. Its pull request: {task.pull_request}"
        return (
            f"it is {task.state} and has no pull request. "
            f"`asdlc task start --resume {id}` opens one"
        )
    if task.state is State.DONE:
        return "it is done: its branch was merged"
    return None


def _unread(doing: str, id: str, found: Found) -> Refused | None:
    """Give the refusal to act on an intent with a document main cannot give.

    It is asked once the remote's main is known to be there, and before anything
    that is worked out from its documents: an unreadable `task.md` would
    otherwise be answered with "no task".
    """
    _, findings = library((), unreadable=found.unreadable_documents)
    paths = unreadable_of(findings, id.split("/")[0])
    if not paths:
        return None
    return Refused(
        f"cannot {doing} {id} while these cannot be read on the remote's main: "
        f"{', '.join(paths)}"
    )


def _cannot_finish(doing: str, id: str, found: Found) -> Refused | None:
    """Give the reason a start can tell beforehand that it could not finish.

    An uncommitted change is one more such reason, and `_dirty` gives it. A
    document of the task's intent that cannot be read is asked about here too.
    """
    if not found.remote:
        return Refused(
            "this repository has no remote named 'origin', so a task's branch has "
            "nowhere to be pushed"
        )
    if not found.main:
        return Refused("the remote has no main branch", Stop.NO_MAIN)
    unread = _unread(doing, id, found)
    if unread is not None:
        return unread
    if found.pulls is None:
        return Refused(
            "this repository's pull requests could not be listed, so one could "
            "not be opened. Is gh installed and signed in, and is 'origin' on GitHub?"
        )
    if not check_lines(found.checks):
        return Refused(
            f"the remote's main has no checks: {CHECKS} holds no command line "
            "there. Put the command lines in it, one to a line, and merge that first"
        )
    return None


def unreadable(said: str) -> str:
    """Word the refusal of a checkout git cannot say the uncommitted changes of."""
    return f"git could not tell what is uncommitted: {said}"


def _dirty(found: Found) -> Refused | None:
    """Give the refusal of a checkout not known to have everything committed."""
    if found.unreadable is not None:
        return Refused(unreadable(found.unreadable))
    if not found.uncommitted:
        return None
    return Refused(
        f"this checkout has uncommitted changes: {', '.join(found.uncommitted)}. "
        "Commit them or remove them first"
    )


def _no_task(id: str) -> Refused:
    slug = id.split("/")[0]
    return Refused(
        f"no task '{id}' on the remote's main, in this checkout or on the "
        f"remote's tasks/{slug}. List them: asdlc task list",
        Stop.NO_TASK,
    )


def _known(found: Found, documents: Sequence[Document]) -> tuple[Task, ...]:
    pulls = found.pulls or ()
    return stated(documents, found.branches, pulls, found.merges, found.spent)


def start(id: str, found: Found, documents: Sequence[Document]) -> Start | Refused:
    """Decide what `asdlc task start` does: the start, or why there is none.

    `documents` are `found.texts`, parsed. The reasons come in the order a
    person can act on them: first what the command could not finish with, then
    a target that names nothing, then the task and the branches themselves.
    """
    stopped = _cannot_finish("start", id, found) or _dirty(found)
    if stopped is not None:
        return stopped
    known = _known(found, documents)
    task = next((task for task in known if task.id == id), None)
    if task is None and not found.cut:
        return _no_task(id)
    reason = refusal(id, known, on=found.on, held=found.held)
    if reason is None and found.left is not None and not leftover(found.left, id):
        reason = (
            f"a local branch '{branch_of(id)}' holds {len(found.left)} commit(s) "
            "that no start made. Rename it or delete it first"
        )
    if reason is None and found.left_merge:
        # `left` lists no merge commit, and one can hold work.
        reason = (
            f"a local branch '{branch_of(id)}' holds a merge commit that the "
            "remote's main lacks. Rename it or delete it first"
        )
    if reason is not None or task is None:
        return Refused(f"cannot start {id}: {reason}")
    # A stale branch is moved to main, so it gets a new start commit there.
    kept = task.branch in read_past(found.merges, found.spent)
    return Start(
        task,
        reuse=found.left is not None,
        started=not found.stale and has_start(found.left or (), id),
        stale=found.stale,
        expected=(found.tip or "") if kept else "",
    )


def resume(id: str, found: Found, documents: Sequence[Document]) -> Resume | Refused:
    """Decide what `asdlc task start --resume` does: the resume, or why there is none.

    `documents` are `found.texts`, parsed. The reasons come in the order `start`
    gives its own in, with one more before an uncommitted change: a merge that
    is in progress on the task's branch. That is work to finish and not a
    change to commit or remove, so it gets its own answer, with the files it
    has left in conflict.

    A local branch with work on it is switched to, and the remote's branch is
    merged into it when that has anything new. A branch with a merge commit the
    remote's main lacks is kept in the same way, as that commit can hold work.
    No local branch, or one that a start left with at most its start commit and
    no merge commit, is put at the remote's commit.
    """
    branch = branch_of(id)
    stopped = _cannot_finish("resume", id, found)
    if stopped is not None:
        return stopped
    if found.merging and found.on == branch:
        return Refused(
            unmerged(branch, found.conflicts, found=True), files=found.conflicts
        )
    dirty = _dirty(found)
    if dirty is not None:
        return dirty
    known = _known(found, documents)
    task = next((task for task in known if task.id == id), None)
    if task is None and not found.cut:
        return _no_task(id)
    past = read_past(found.merges, found.spent)
    reason = refusal(id, known, on=found.on, held=found.held, resume=True, past=past)
    if reason is None and branch not in found.branches:
        # A pull request from a fork can name the branch when the remote has none.
        reason = _not_started(id)
    if reason is not None or task is None:
        return Refused(f"cannot resume {id}: {reason}")
    replace = found.left is None or (leftover(found.left, id) and not found.left_merge)
    return Resume(
        task,
        reuse=found.left is not None,
        replace=replace,
        pull=next((pull for pull in found.pulls or () if pull.branch == branch), None),
        merge=found.behind and not replace,
    )


def stop(id: str, found: Found, documents: Sequence[Document]) -> Stoppable | Refused:
    """Decide whether `asdlc task stop` can go on with a task, or why it cannot.

    `found` is what a start reads too, and `documents` are `found.texts`, parsed.
    The task has to be on the remote's main, started, and the one the checkout is
    on, with nothing uncommitted and checks to run.
    """
    if not found.remote:
        return Refused("this repository has no remote named 'origin'")
    if not found.main:
        return Refused("the remote has no main branch", Stop.NO_MAIN)
    unread = _unread("stop", id, found)
    if unread is not None:
        return unread
    known = _known(found, documents)
    task = next((task for task in known if task.id == id), None)
    if task is None:
        return Refused(
            f"no task '{id}' on the remote's main. List them: asdlc task list",
            Stop.NO_TASK,
        )
    refused = f"cannot stop {id}: "
    if found.pulls is None:
        return Refused(
            refused + "this repository's pull requests could not be listed. Is gh "
            "installed and signed in, and is 'origin' on GitHub?"
        )
    branch = branch_of(id)
    pull = next((pull for pull in found.pulls if pull.branch == branch), None)
    if pull is None and task.state is State.DONE:
        return Refused(refused + "it is done: its branch was merged")
    if pull is None and branch in read_past(found.merges, found.spent):
        return Refused(refused + _plan_alone(id))
    if branch not in found.branches:
        return Refused(refused + _not_started(id))
    if pull is None:
        return Refused(
            f"{refused}it has no open pull request. "
            f"`asdlc task start --resume {id}` opens one"
        )
    if found.on != branch:
        where = f"on '{found.on}'" if found.on else "on no branch"
        return Refused(f"{refused}this checkout is {where}, not on '{branch}'")
    if found.merging:
        reason = unmerged(branch, found.conflicts, found=True)
        return Refused(reason, files=found.conflicts)
    dirty = _dirty(found)
    if dirty is not None:
        return dirty
    lines = check_lines(found.checks)
    if not lines:
        return Refused(
            f"{refused}the remote's main has no checks: {CHECKS} holds no command "
            "line there"
        )
    return Stoppable(task, pull, lines)


def outcome(
    statuses: Sequence[int], left: Sequence[str], faults: Sequence[str] = ()
) -> Outcome:
    """Say whether the pull request is ready for review or stays a draft.

    It is ready when every check exited 0, the checks left no file changed or
    untracked, and nothing is at fault.
    """
    failed = any(statuses) or left or faults
    return Outcome.DRAFT if failed else Outcome.READY


def untaken(porcelain: str, branch: str, taken: bool, said: str) -> str | None:
    """Say why a push of a task's branch was not taken; None when it was.

    `porcelain` is what `git push --porcelain` printed, `taken` whether git
    exited 0, and `said` what it printed on stderr.
    """
    if taken and answer(porcelain, branch) not in ("", "!"):
        return None
    lines = porcelain.splitlines()
    theirs = next((line for line in lines if line.startswith("!")), "")
    moved = ("(stale info)", "(fetch first)", "(non-fast-forward)")
    if any(why in theirs for why in moved):
        return (
            f"the remote's '{branch}' changed while the checks ran, so "
            "nothing was pushed or posted. Run this again"
        )
    reason = said or theirs.rpartition("\t")[2] or "git gave no reason"
    return f"the push of '{branch}' was not taken: {reason}"


def moved(before: str, after: str) -> str | None:
    """Say why checks run on `before` do not count when the branch is at `after`."""
    if before == after:
        return None
    return (
        "a commit was made while the checks ran, so what they checked is not the "
        "branch. Nothing was pushed or posted. Run this again"
    )


def must_mark(outcome: Outcome, now: Pull | None) -> bool:
    """Say whether the pull request's state has to be changed to match an outcome.

    `now` is the pull request as it is listed at this moment, and None when it
    could not be read. Then it is made a draft to be safe, and never ready.
    """
    draft = outcome is Outcome.DRAFT
    return draft if now is None else now.draft != draft


def dropped(branch: str, lacking: bool) -> str | None:
    """Say why a branch is not pushed when it has lost the remote's commit.

    `lacking` says the commit to be pushed does not contain the one the remote's
    branch was read at. The push is leased, so it would write over that one.
    """
    if not lacking:
        return None
    return (
        f"the checkout no longer holds what the remote has on '{branch}', so a "
        "push would write over it. Nothing was pushed or posted. Run this again"
    )


def stand_ins(text: str, checkout: str, main: str, home: str) -> str:
    """Replace the local paths in a check's output with short stand-ins.

    `main` is the main checkout, which is replaced only when `checkout` is a
    linked worktree, so the two differ. The longest path goes first, so that one
    inside another is not left half replaced.
    """
    names = {home: "~", main: "<repository>", checkout: "<checkout>"}
    for path in sorted(names, key=len, reverse=True):
        if len(path) > 1:  # a home of `/` would replace every slash
            text = text.replace(path, names[path])
    return text


def _from(lines: Sequence[str], room: int) -> int:
    """Give where the whole lines that fit a room begin, counting from the end."""
    at = len(lines)
    while at and len(lines[at - 1]) <= room:
        room -= len(lines[at - 1])
        at -= 1
    return at


def _cut(output: str, room: int) -> str:
    """Cut an output from the top to fit a room, on a line where one will fit.

    Blank lines after the last line with text give way to that line. When the line
    still does not fit, its end is kept.
    """
    if len(output) <= room:
        return output
    lines = output.splitlines(keepends=True)
    # The note's own length is taken from the room, at its longest.
    left = room - len(f"[{len(lines)} lines cut]\n")
    first = _from(lines, left)
    tail = "".join(lines[first:])
    if tail.strip() or not output.strip():
        return f"[{first} lines cut]\n{tail}"
    last = max(at for at, line in enumerate(lines) if line.strip())
    upto = lines[: last + 1]
    first = _from(upto, left)
    if first <= last:
        cut = len(lines) - len(upto[first:])
        return f"[{cut} lines cut]\n" + "".join(upto[first:])
    text = lines[last].splitlines()[0]
    ending = lines[last][len(text) :]
    note = f"[{len(lines)} lines cut, and the start of one]\n"
    size = room - len(note) - len(ending)
    # text[-0:] is the whole line, so no room for a character is tested for.
    if size <= 0:
        return f"[{len(lines)} lines cut]\n"
    note = f"[{len(lines) - 1} lines cut, and the start of one]\n"
    return note + text[-size:] + ending


def fitted(outputs: Sequence[str], room: int) -> tuple[str, ...]:
    """Cut outputs so that together they fit a room.

    A short one is kept whole, and what it does not need goes to the longer ones.
    """
    shares = [0] * len(outputs)
    order = sorted(range(len(outputs)), key=lambda at: len(outputs[at]))
    for taken, at in enumerate(order):
        shares[at] = min(len(outputs[at]), max(room, 0) // (len(order) - taken))
        room -= shares[at]
    return tuple(
        _cut(output, share) for output, share in zip(outputs, shares, strict=True)
    )


def clipped(message: str) -> str:
    """Cut a commit message to what the comment quotes of one, from its end."""
    message = message.strip()
    if len(message) <= COMMIT_LIMIT:
        return message
    return f"{message[: COMMIT_LIMIT - 6]} [cut]"


def sized(outputs: Sequence[str], worded: Callable[[Sequence[str]], str]) -> str:
    """Word a comment with its outputs cut to what the rest of it leaves.

    `worded` gives the comment with the outputs it is handed.
    """
    # The rest of the comment is measured first; the outputs get what is left,
    # less the newline its block adds to each output that does not end with one.
    room = ROOM - len(worded([""] * len(outputs))) - len(outputs)
    return held(worded(fitted(outputs, room)))


def held(comment: str) -> str:
    """Hold a whole comment to ROOM, by cutting its middle when it is longer.

    Cutting the outputs does not bound what else a comment holds: the files the
    checks left, the number of commit messages, or a fence as long as a run of
    backticks in an output. A comment GitHub refuses would keep a pull request
    from ever being marked ready.
    """
    if len(comment) <= ROOM:
        return comment
    note = "\n\n[the middle of this comment is cut]\n\n"
    half = (ROOM - len(note)) // 2
    return comment[:half] + note + comment[-half:]


def _after_start(commits: Sequence[Commit], id: str) -> tuple[Commit, ...]:
    """Give a branch's commits without the empty one that records its start."""
    subject = start_subject(id)
    return tuple(one for one in commits if one.files or one.subject != subject)


def _own_plan(slug: str, task: str) -> tuple[str, ...]:
    return (f"intent/{slug}/tasks/{task}/plan.md",)


def plan_only(
    size: str,
    commits: Sequence[Commit],
    changed: Sequence[str],
    slug: str,
    task: str,
) -> bool:
    """Say whether a task of size 8 has only its plan on its branch so far.

    `commits` are those the branch has and main lacks, oldest first, without
    merge commits, and `changed` the files the branch changes against main, which
    holds what a merge commit added too. However many commits there are: a plan
    revised after a person read it is still only a plan.
    """
    work = _after_start(commits, f"{slug}/{task}")
    plan = _own_plan(slug, task)
    only = tuple(changed) == plan and all(one.files == plan for one in work)
    return size == "8" and bool(work) and only


def faults(
    size: str, has_plan: bool, commits: Sequence[Commit], slug: str, task: str
) -> tuple[Fault, ...]:
    """List the commits that break a rule about what a commit may hold.

    The intent's plan changes only in a commit with code, and a task of size 8
    starts with a commit of its own plan alone, unless `has_plan` says main has
    that plan already. `commits` are as `plan_only` has them.
    """
    work = _after_start(commits, f"{slug}/{task}")
    found = []
    if size == "8" and not has_plan and work and work[0].files != _own_plan(slug, task):
        rule = (
            "is the first after the start of a task of size 8, and is not its own "
            "plan alone"
        )
        found.append(Fault(work[0], rule))
    for one in work:
        alone = all(path.startswith("intent/") for path in one.files)
        if f"intent/{slug}/plan.md" in one.files and alone:
            rule = (
                "changes the intent's plan.md and no file outside intent/, and the "
                "plan changes in the commit that departs from it"
            )
            found.append(Fault(one, rule))
    return tuple(found)


def named(fault: Fault) -> str:
    """Name a commit at fault with the rule it breaks."""
    return f"commit {fault.commit.id[:7]} '{fault.commit.subject}' {fault.rule}"
