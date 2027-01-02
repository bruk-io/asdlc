"""The asdlc command. It reads through `io`, decides in `domain`, and speaks
through `presentation`. Nothing else imports all three.

The grammar is `asdlc <noun> <verb> [target] [flags]`: singular nouns, verbs from
a closed set, at most one positional, and everything else a flag.

Exit statuses: 0 success; 1 the command ran and found something wrong; 2 bad
usage; 3 the target matched nothing; 4 there is no repository or no main to
compare with; 130 interrupted.
"""

import contextlib
import functools
import json
import os
import sys
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any, Concatenate, cast

import click

from asdlc.domain import build, evals, marks, policies, review, roots, scaffold
from asdlc.domain.documents import (
    Document,
    Finding,
    Kind,
    step_delivers,
    step_of,
)
from asdlc.domain.guard import (
    Cause,
    Diffed,
    Lost,
    Pushed,
    PushFacts,
    Ruling,
    Verdict,
    closed,
    guard,
    judged,
    judged_push,
    named_by_git,
    plan_branch,
    refusals,
    reports_missing,
    stopping,
    undiffed,
    unsaid,
    uses_asdlc,
    waiting,
)
from asdlc.domain.lint import (
    about,
    known_slugs,
    library,
    library_under_policies,
    unreadable_of,
)
from asdlc.domain.measures import (
    INDICATORS,
    SHALLOW,
    Change,
    Commit,
    Event,
    Measure,
    PullRequest,
    first_ready_commit,
    measures,
    planned,
    since,
    why_unread,
)
from asdlc.domain.merge import GRANT_COMMAND, Act, Checkout, acts, is_main, refusal
from asdlc.domain.requirements import (
    Requirement,
    in_default_list,
    lineage,
    requirement_ids,
    requirements,
)
from asdlc.domain.shell import Folder, Push, parts, push_folders
from asdlc.domain.tasks import (
    Pull,
    Task,
    branch_of,
    changed_intents,
    done,
    intents,
    merged_branches,
    of_intent,
    stated,
    tasks,
)
from asdlc.io import checks, files, git, github, grants
from asdlc.io import evals as copies
from asdlc.io.hook import (
    read_file_write,
    read_gated_call,
    read_push_lines,
    read_repository_write,
    read_session,
    read_shell_command,
    read_typed_command,
)
from asdlc.presentation import data, output, pull, text
from asdlc.presentation import hook as hook_text

FAILED = 1
NO_TARGET = 3
NO_REPOSITORY = 4
INTERRUPTED = 130

_STOPS = {
    build.Stop.REFUSED: FAILED,
    build.Stop.NO_TASK: NO_TARGET,
    build.Stop.NO_MAIN: NO_REPOSITORY,
}

_SETTINGS = {"help_option_names": ["-h", "--help"]}


@dataclass(frozen=True)
class Options:
    """The flags every command has."""

    root: Path
    root_given: bool  # --root was on the command line
    json: bool
    quiet: bool
    verbose: bool


def universal[**P, R](
    command: Callable[Concatenate[Options, P], R],
) -> Callable[..., R]:
    """Add the flags every command has, and hand them over as one `Options`."""
    flags = [
        click.option(
            "--root",
            type=click.Path(file_okay=False, path_type=Path),
            default=None,
            help="The repository to act on. Defaults to the current folder.",
        ),
        click.option("--json", "as_json", is_flag=True, help="Machine-readable."),
        click.option("-q", "--quiet", is_flag=True, help="Identifiers only."),
        click.option("-v", "--verbose", is_flag=True, help="Diagnostics on stderr."),
        click.option("--color/--no-color", default=False, help="Colour. Off."),
        click.option("--input/--no-input", "reads", default=False, help="Never asks."),
    ]

    def wrapped(
        root: Path | None,
        as_json: bool,
        quiet: bool,
        verbose: bool,
        color: bool,
        reads: bool,
        **rest: Any,
    ) -> R:
        given = root is not None
        options = Options(root or Path("."), given, as_json, quiet, verbose)
        # `rest` is what click passes for the command's own parameters.
        return cast("Callable[..., R]", command)(options, **rest)

    wrapped.__name__ = command.__name__
    wrapped.__doc__ = command.__doc__
    for flag in reversed(flags):
        wrapped = flag(wrapped)
    return wrapped


def _fail(message: str, status: int) -> click.exceptions.Exit:
    click.echo(text.error(message), err=True)
    return click.exceptions.Exit(status)


def _note(options: Options, message: str) -> None:
    if options.verbose:
        click.echo(message, err=True)


def _emit(rendered: str) -> None:
    if rendered:
        click.echo(rendered)


def _refuse_root(options: Options) -> None:
    """Refuse a root that would be judged in place of the repository's documents."""
    root = options.root
    top = git.top(root)
    facts = roots.Root(
        folder=files.is_folder(root),
        given=options.root_given,
        in_git_folder=git.inside_git_folder(root),
        below=files.inside(root, top) if top else None,
    )
    match roots.refusal(facts):
        case roots.Refusal.NO_FOLDER:
            raise click.UsageError(text.missing_folder(root))
        case roots.Refusal.IN_GIT_FOLDER:
            raise click.UsageError(text.in_git_folder())
        case roots.Refusal.BELOW_TOP:
            assert top is not None  # `below` is read from it
            raise click.UsageError(text.below_top(top))


def _refuse_nested_root(options: Options) -> None:
    """Refuse a `--root` below the top before a new command changes anything."""
    root = options.root
    top = git.top(root)
    facts = roots.Root(
        folder=files.is_folder(root),
        given=options.root_given,
        in_git_folder=git.inside_git_folder(root),
        below=files.inside(root, top) if top else None,
    )
    if roots.refuses_new(facts):
        assert top is not None  # `below` is read from it
        raise click.UsageError(text.root_below_top(top))


def _library(options: Options) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    texts, unreadable = files.document_texts(options.root)
    documents, found = library(texts, unreadable=unreadable)
    _note(options, f"read {len(documents)} documents under {options.root}/intent")
    return documents, found


def _checked(root: Path) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Read the documents and the policy list, and judge one against the other.

    Only lint does this. The other readers of the library warn about no policy.
    """
    texts, unreadable = files.document_texts(root)
    listed, undecodable = files.read_utf8(root / policies.PATH)
    return library_under_policies(
        texts,
        listed,
        files.skill_names(root),
        unreadable,
        list_undecodable=undecodable,
    )


def _name_unreadable(found: tuple[Finding, ...], ref: str | None = None) -> None:
    """Name on stderr each document that cannot be read, and the ref it was at."""
    for finding in found:
        if finding.rule == "unreadable":
            click.echo(text.unreadable_line(finding, ref), err=True)


def _warn_of(found: tuple[Finding, ...], ref: str | None = None) -> None:
    _name_unreadable(found, ref)
    if found:
        click.echo(text.may_be_wrong(len(found)), err=True)


def _uses_asdlc(root: Path, on_main: frozenset[str]) -> bool:
    """Say whether the repository uses asdlc, reading its history only if need be."""
    held = None if on_main else git.paths_held(root)
    return uses_asdlc(on_main, held)


def _main(options: Options) -> tuple[Path, str] | None:
    """Give the repository and the ref that stands for main; None without them."""
    root = git.repository(options.root)
    ref = git.base(root) if root else None
    return (root, ref) if root and ref else None


def _repository(options: Options) -> tuple[Path, str]:
    found = _main(options)
    if found is None:
        raise _fail(
            f"{options.root} is not a git repository with a main branch",
            NO_REPOSITORY,
        )
    return found


def _drop_gone(root: Path, deadline: float) -> bool:
    """Remove each task's ref that the fetch does not cover and the remote lacks.

    Such a ref was brought in by itself, so the pruning fetch leaves it when its
    branch is deleted, and it would go on reading as a claim. False when the
    remote gave no answer by `deadline`, and then none is removed.
    """
    alone = build.uncovered(git.remote_branches(root), git.fetch_refspecs(root))
    found = git.remote_heads(root, alone, deadline - time.monotonic())
    if found is None:
        return False
    for branch in alone:
        if branch not in found:
            git.drop_remote_ref(root, branch)
    return True


def _fetched(options: Options, must: bool) -> float:
    """Fetch from the remote before a command reads what is on it.

    A repository with no remote is not fetched, and that is no failure. When the
    fetch fails the command says so. With `must` it stops there, and without it
    it carries on with what was last fetched.

    Give the deadline, on `time.monotonic`, that the fetch and whatever else is
    asked of the remote before the command reads it have to share.
    """
    deadline = time.monotonic() + git.FETCH_LIMIT
    root = git.repository(options.root)
    if root is None or not git.has_remote(root):
        return deadline
    if git.fetch(root) and _drop_gone(root, deadline):
        _note(options, "fetched from the remote")
        return deadline
    failed = "could not fetch from the remote"
    if must:
        raise _fail(failed, FAILED)
    click.echo(text.warning(f"{failed}, so this is as of the last fetch"), err=True)
    return deadline


def _brought_in(root: Path, id: str, deadline: float) -> None:
    """Bring the branch of the task a command names in from the remote.

    The fetch before this follows the clone's settings, which in a single-branch
    or `--depth 1` clone leave the branch out. It has until `deadline`, which it
    shares with that fetch. A repository with no remote is not asked.
    """
    if not git.has_remote(root):
        return
    if not git.fetch_branch(root, branch_of(id), deadline - time.monotonic()):
        raise _fail("could not fetch from the remote", FAILED)


@dataclass(frozen=True)
class Accepted:
    """The text of the documents on the remote's main, and where it was read."""

    texts: tuple[tuple[str, str], ...]
    unreadable: tuple[tuple[str, str], ...]
    prefix: str = ""  # the folder `--root` is, from the top of its repository
    at: tuple[Path, str] | None = None  # the repository and the ref; None for files


def _prefix(options: Options, root: Path) -> str:
    """Give the folder `--root` is, as `Accepted` holds it."""
    below = files.inside(options.root, root)
    return "" if below in (None, ".") else f"{below}/"


def _accepted(options: Options) -> Accepted:
    """Read the documents `_remote_library` gives, as text."""
    found = _main(options)
    if found is None:
        return Accepted(*files.document_texts(options.root))
    root, ref = found
    prefix = _prefix(options, root)
    return Accepted(*git.document_texts_at(root, ref, prefix), prefix, found)


def _remote_library(
    options: Options,
) -> tuple[tuple[Document, ...], tuple[Finding, ...], str | None]:
    """Give the documents the `task` commands read: those on the remote's main.

    A repository with no remote has its local main read. A `--root` below the top
    of its repository reads that folder's `intent/` on main. Where there is no
    repository with a main, the files are read, as `_library` reads them.

    The last of what is given is the ref that was read, and None for the files.
    """
    read = _accepted(options)
    documents, findings = library(read.texts, unreadable=read.unreadable)
    if read.at is None:
        _note(options, f"read {len(documents)} documents under {options.root}/intent")
        return documents, findings, None
    ref = read.at[1]
    where = f"{read.prefix}intent at {ref}"
    _note(options, f"read {len(documents)} documents under {where}")
    return documents, findings, ref


def _merged(options: Options) -> frozenset[str]:
    found = _main(options)
    if found is None:
        _note(options, "no git repository with a main branch, so nothing reads as done")
        return frozenset()
    return merged_branches(git.merges(*found))


def _pulls(root: Path) -> tuple[Pull, ...] | None:
    """Give the open pull requests as the domain's records; None when not listed."""
    rows = github.open_pulls(root)
    return None if rows is None else tuple(Pull(*row) for row in rows)


def _tasks(options: Options, documents: tuple[Document, ...]) -> tuple[Task, ...]:
    """Every task with its state, from the branches, pull requests and merges."""
    found = _main(options)
    if found is None:
        return tasks(documents, merged=_merged(options))
    root, ref = found
    listed = _pulls(root)
    if listed is None:
        program = github.program(root)
        _note(
            options,
            f"{program} listed no pull requests, so no task reads as in review",
        )
    return stated(
        documents,
        git.branches(root),
        listed or (),
        git.merges(root, ref),
        git.branches_within(root, ref),
    )


def _changed(options: Options) -> frozenset[str]:
    """Give the intents whose change is merged, by the documents `--root` reads."""
    found = _main(options)
    if found is None:
        return frozenset()
    root, ref = found
    below = files.inside(options.root, root)
    prefix = "" if below in (None, ".") else f"{below}/"
    return changed_intents(git.merges(root, ref), f"{prefix}intent/")


def _requirements(options: Options) -> tuple[Requirement, ...]:
    documents, found = _library(options)
    _warn_of(found)
    finished = done(tasks(documents, merged=_merged(options)))
    accepted = None
    if _main(options) is not None:
        # Of main's findings, which are not the checkout's, only the documents
        # that cannot be read are named, where the reader says which ref it read.
        on_main, broken, ref = _remote_library(options)
        _name_unreadable(broken, ref)
        accepted = requirement_ids(on_main)
    return requirements(documents, finished, _changed(options), accepted)


def _split(target: str) -> tuple[str, str | None]:
    """Read a target as an intent's slug, or as <slug>/<task>."""
    parts = target.split("/")
    if len(parts) > 2 or not all(scaffold.well_named(part) for part in parts):
        raise click.UsageError(
            f"'{target}' is not <slug> or <slug>/<task>: lowercase words, digits "
            "and hyphens"
        )
    return parts[0], parts[1] if len(parts) == 2 else None


def _write(
    root: Path,
    ref: str,
    kind: Kind,
    slug: str,
    task: str | None,
    branch: str,
    fields: Mapping[str, str | tuple[str, ...]],
    title: str,
) -> str:
    """Get onto the document's branch, write the document, and give its path."""
    _on_branch(root, ref, branch)
    relative = scaffold.path(kind, slug, task)
    text_ = scaffold.document(kind, files.template(kind), fields, title)
    if not files.write_new(root / relative, text_):
        raise _fail(f"{relative} already exists", FAILED)
    return relative


def _print_written(options: Options, relative: str, branch: str) -> None:
    """Say which document was written, and on which branch."""
    _note(options, f"wrote {relative} on '{branch}'")
    click.echo(json.dumps(relative) if options.json else relative)


def _on_branch(root: Path, ref: str, branch: str) -> None:
    """Switch to a branch, making it from main once what it builds on is merged."""
    if git.current_branch(root) == branch:
        return
    if git.has_branch(root, branch):
        _switched(branch, git.switch(root, branch))
        return
    reason = waiting(branch, git.documents_on(root, ref))
    if reason is not None:
        raise _fail(f"cannot start '{branch}': {reason}", FAILED)
    made = git.create_branch(root, branch, ref)
    if not made.ok:
        _say(made.err)
        raise _fail(f"git would not create '{branch}'", FAILED)
    _switched(branch, made)


def _record_start(root: Path, ref: str, slug: str, branch: str) -> None:
    """Make the branch's first commit, an empty one, so git holds when work began.

    The time from that commit to the one that adds `intent.md` is how long the
    intent took to capture. A branch that has a commit already has its start.
    """
    written = files.has_file(root / scaffold.path(Kind.INTENT, slug))
    if written or git.ahead(root, ref):
        return
    if not git.commit_empty(root, f"Start intent {slug}"):
        raise _fail(
            f"git would not record the start of '{branch}'. It makes a commit, so "
            "git has to know who is committing: set user.name and user.email",
            FAILED,
        )


def _read_checkout(
    root: Path,
) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Read the working tree's documents for a command that writes one.

    Such a command warns of no finding, so what cannot be read is named here.
    """
    texts, unreadable = files.document_texts(root)
    documents, found = library(texts, unreadable=unreadable)
    _name_unreadable(found)
    return documents, found


def _title_in(documents: tuple[Document, ...], slug: str) -> str:
    """Give the title of an intent among the documents; empty when it has none."""
    return next(
        (d.title for d in documents if d.slug == slug and d.kind is Kind.INTENT), ""
    )


def _title_of(root: Path, slug: str) -> str:
    """Give the title of an intent in the working tree; empty when it has none."""
    documents, _ = _read_checkout(root)
    return _title_in(documents, slug)


def _top(options: Options) -> Path:
    """Give the checkout a start acts on: `--root` has to be its top folder."""
    root = git.repository(options.root)
    if root is None:
        raise _fail(f"{options.root} is not a git repository", NO_REPOSITORY)
    if files.inside(options.root, root) != ".":
        raise click.UsageError(
            f"--root has to be the top of its checkout, which is {root}"
        )
    return root


def read_start(root: Path, id: str) -> build.Found:
    """Read what a start or a resume of the task `<slug>/<task>` decides from, once.

    `root` is the top of the checkout. The remote is read as it was last
    fetched, so the caller fetches first. Each fact is one call into `io`, and
    this is where they become the plain data the domain decides from.
    """
    slug, name = id.split("/")
    branch = f"refs/heads/{branch_of(id)}"
    document = scaffold.path(Kind.TASK, slug, name)
    here = files.has_file(root / document)
    main = git.REMOTE_MAIN
    left = (
        git.commits(root, f"{main}..{branch}") if git.has_branch(root, branch) else None
    )
    theirs = f"refs/remotes/origin/{branch_of(id)}"
    merging = git.merging(root)
    uncommitted, unreadable = git.uncommitted(root)
    texts, unreadable_documents = git.document_texts_at(root, main)
    return build.Found(
        remote=git.has_remote(root),
        main=git.has_branch(root, main),
        pulls=_pulls(root),
        checks=git.file_at(root, main, build.CHECKS),
        uncommitted=uncommitted,
        unreadable=unreadable,
        texts=texts,
        unreadable_documents=unreadable_documents,
        branches=git.remote_branches(root),
        merges=git.merges(root, main),
        spent=git.branches_within(root, main),
        tip=git.commit_at(root, theirs) or None,
        cut=here or document in git.documents_on(root, f"origin/tasks/{slug}"),
        on=git.current_branch(root),
        held=git.held_elsewhere(root),
        left=None if left is None else tuple(build.Commit(*row) for row in left),
        behind=left is not None and git.lacks(root, branch, theirs),
        left_merge=left is not None and git.holds_merge(root, f"{main}..{branch}"),
        stale=left is not None and git.lacks(root, branch, main),
        merging=merging,
        conflicts=git.conflicts(root) if merging else (),
    )


def _after_losing(
    root: Path, flag: str, branch: str
) -> tuple[tuple[Pull, ...], str | None]:
    """Read what another start left, once a push has lost to it.

    The fetch is so the task reads as claimed here from now on, and the pull
    requests are for the reason to name the one that won. The remote is also
    asked what it has the branch at, which tells a claim by another start from a
    refusal of the remote's own. Nothing is read when the push got no answer
    about the branch at all.
    """
    if flag not in ("=", "!"):
        return (), None
    deadline = time.monotonic() + git.FETCH_LIMIT
    if git.fetch(root):
        _drop_gone(root, deadline)
    return _pulls(root) or (), git.remote_branch(root, branch)


def _say(message: str) -> None:
    """Print on stderr what a program said, when it said anything."""
    if message.strip():
        click.echo(message.strip(), err=True)


def _switched(branch: str, moved: git.Ran) -> None:
    """Refuse a switch that git refused, or could not create a file in."""
    missing = build.uncreated(moved.err)
    if moved.ok and not missing:
        return
    _say(moved.err)
    if missing:
        reason = f"git could not create a file as it switched to '{branch}'"
    else:
        reason = f"git would not switch to '{branch}'"
    raise _fail(reason, FAILED)


def _carry_out(root: Path, start: build.Start) -> str:
    """Do what a start decided: the branch, the start commit, the push, the draft.

    Give the pull request's link. When any of it fails this raises, and the
    caller puts the checkout back. A draft that cannot be opened also takes the
    branch off the remote again, while the remote still has this start's commit.
    """
    task = start.task
    if start.stale:
        moved = git.switch_at(root, task.branch, git.REMOTE_MAIN)
    elif start.reuse:
        moved = git.switch(root, task.branch)
    else:
        moved = git.switch_new(root, task.branch, git.REMOTE_MAIN)
    _switched(task.branch, moved)
    recorded = start.started or git.commit_empty(root, build.start_subject(task.id))
    if not recorded:
        raise _fail(
            f"git would not record the start of '{task.branch}'. It makes a commit, "
            "so git has to know who is committing: set user.name and user.email",
            FAILED,
        )
    pushed = git.push_claim(root, task.branch, start.expected)
    if not build.claimed(pushed.out, task.branch, start.expected):
        flag = build.answer(pushed.out, task.branch)
        if pushed.err.strip():
            click.echo(pushed.err.strip(), err=True)
        pulls, held = _after_losing(root, flag, task.branch)
        reason = build.lost_claim(task.id, flag, pulls, held, start.expected)
        raise _fail(reason, FAILED)
    opened = github.open_draft(
        root, task.branch, pull.title(task), pull.description(task)
    )
    if not opened.ok:
        if opened.err:
            click.echo(opened.err, err=True)
        deleted = git.delete_remote(root, task.branch, git.head(root))
        raise _fail(build.unopened(task.id, deleted), FAILED)
    return opened.out


def _as_draft(root: Path, resume: build.Resume) -> str:
    """Leave a resumed task with a draft pull request, and give its link.

    One is opened when the branch has none, and one that was ready is made a
    draft again. When that fails this raises.
    """
    task, theirs = resume.task, resume.pull
    if theirs is None:
        opened = github.open_draft(
            root, task.branch, pull.title(task), pull.description(task)
        )
        if not opened.ok:
            if opened.err:
                click.echo(opened.err, err=True)
            raise _fail(
                f"the pull request for '{task.branch}' could not be opened, so "
                f"{task.id} still has none",
                FAILED,
            )
        return opened.out
    if not theirs.draft:
        undone = github.set_ready(root, theirs.number, ready=False)
        if not undone.ok:
            if undone.err:
                click.echo(undone.err, err=True)
            raise _fail(
                f"the pull request {theirs.link} could not be made a draft again, "
                f"so {task.id} is still in review",
                FAILED,
            )
    return theirs.link


def _carry_on(root: Path, resume: build.Resume) -> tuple[str, bool, str | None]:
    """Do what a resume decided: the switch, the pull request, then the merge.

    Give the pull request's link, whether the branch is left with no merge to
    finish, and what git wrote when the merge failed with none in progress.
    When the switch or the pull request fails this raises, and the caller puts
    the checkout back. The merge is last, so a task whose merge is left in
    conflict has its draft by then and reads as claimed. A merge left in
    conflict is not a failure here: the caller says what is in conflict, and
    leaves the checkout as git left it. Nor does any other failed merge raise:
    the caller puts the checkout back first, and then says what is left.
    """
    task = resume.task
    if resume.replace:
        moved = git.switch_from_remote(root, task.branch)
    else:
        moved = git.switch(root, task.branch)
    _switched(task.branch, moved)
    link = _as_draft(root, resume)
    if not resume.merge:
        return link, True, None
    merged = git.merge(root, f"origin/{task.branch}")
    if merged.ok:
        return link, True, None
    if git.merging(root):
        return link, False, None
    _say(merged.err)
    return link, False, merged.err


def _put_back(
    root: Path, position: str, branch: str, made: bool, commit: str = ""
) -> None:
    """Undo a start, a resume or a `new` that failed after it moved the checkout.

    The checkout goes back where it was. The local branch goes when this run
    made it, and stays when it was there before: at `commit` when one is given,
    and otherwise as the run left it.
    """
    if position != branch:
        if not git.switch_back(root, position):
            click.echo(
                text.warning(f"could not put the checkout back on '{position}'"),
                err=True,
            )
        elif made:
            git.delete_branch(root, branch)
    if not commit or git.commit_at(root, f"refs/heads/{branch}") == commit:
        return
    if position == branch:
        moved = git.move_checkout(root, commit)
    else:
        moved = git.move_branch(root, branch, commit)
    if not moved:
        click.echo(text.warning(f"could not put '{branch}' back at {commit}"), err=True)


@contextmanager
def _putting_back(root: Path, branch: str) -> Iterator[None]:
    """Put the checkout back when what a `new` command does inside this raises.

    Enter it before getting onto the document's branch: it notes where the
    checkout is, and whether the branch is there already.
    """
    position, made = git.position(root), not git.has_branch(root, branch)
    try:
        yield
    except BaseException:
        _put_back(root, position, branch, made)
        raise


def _refuse_unreadable(found: tuple[Finding, ...], slug: str, doing: str) -> None:
    """Refuse to act on an intent with a document that cannot be read."""
    paths = unreadable_of(found, slug)
    if paths:
        raise _fail(text.unreadable_refusal(doing, paths), FAILED)


def _conflicts(options: Options, paths: tuple[str, ...]) -> None:
    """Print the files a merge has left in conflict, one to a line."""
    if paths:
        _emit(
            output.listing(
                paths,
                line=str,
                identifier=str,
                document=str,
                as_json=options.json,
                quiet=options.quiet,
            )
        )


@click.group(context_settings=_SETTINGS)
def cli() -> None:
    """asdlc <noun> <verb> [target] [flags]"""


@cli.command("version", context_settings=_SETTINGS)
@universal
def show_version(options: Options) -> None:
    """Print the version."""
    found = package_version("asdlc")
    _emit(
        output.single(
            text=found,
            identifier=found,
            document=data.version(found),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _closed(options: Options, root: Path, ref: str) -> list[PullRequest] | str:
    """Read the closed pull requests; give why not when they cannot be read."""
    if not git.has_remote(root):
        return why_unread(False, "")
    _note(options, "asking GitHub for the closed pull requests and their timelines")
    rows = github.closed_pulls(root)
    events = None
    if not isinstance(rows, str):
        events = github.timelines(root, [r[0] for r in rows])
    if isinstance(rows, str) or events is None:
        _note(options, f"{github.program(root)} did not give the pull requests")
        return why_unread(True, rows if isinstance(rows, str) else "")
    files = git.merged_files(root, ref)
    return [
        PullRequest(
            number,
            branch,
            author,
            opened,
            merged,
            draft,
            tuple(Event(*row) for row in events[number]),
            files.get(commit) if merged is not None else (),
            base,
            head,
            commit,
        )
        for number, branch, author, opened, merged, commit, draft, base, head in rows
    ]


def _recorded(root: Path) -> tuple[evals.Run, ...]:
    """Read the record of eval runs, and say when a line of it is not one."""
    held, broken = evals.runs(files.read_text(root / evals.RECORD))
    if broken:
        click.echo(
            text.warning(f"{evals.RECORD}: {broken} lines are not a run"), err=True
        )
    return held


def _measures(options: Options) -> tuple[Measure, ...]:
    """Read what the measures are worked out from, and work them out."""
    root = git.repository(options.root)
    ref = git.base(root) if root else None
    if root is None or ref is None:
        raise _fail("no repository with a main to measure", NO_REPOSITORY)
    _fetched(options, must=False)
    history = [Commit(*row) for row in git.history(root, ref)]
    documents, broken, read_at = _remote_library(options)
    _warn_of(broken, read_at)
    found = _closed(options, root, ref)
    pulls, unread = (None, found) if isinstance(found, str) else (found, "")
    check_runs = {}
    if pulls is not None:
        judged = filter(None, map(first_ready_commit, pulls))
        check_runs = github.check_runs(root, judged)
    listed = planned(documents, _tasks(options, documents))
    record = _recorded(root)
    evaluated, every_run = (
        [
            Change(run.case, float(run.verdict == evals.Result.PASSED), int(run.at))
            for run in runs
        ]
        for runs in (evals.current(record), evals.counted(record))
    )
    return measures(
        history,
        pulls,
        check_runs,
        listed,
        evaluated,
        end=int(time.time()),
        shallow=git.is_shallow(root),
        held=git.commit_ids(root, ref),
        unread=unread,
        recorded=every_run,
    )


@cli.group(context_settings=_SETTINGS)
def measure() -> None:
    """One of the course's indicators of whether the work goes well."""


def _limited(found: Sequence[Measure], date: datetime | None) -> list[Measure]:
    """Keep the changes of each measure from a date on, when one is given."""
    if date is None:
        return list(found)
    when = int(date.replace(tzinfo=UTC).timestamp())
    return [since(measure, when) for measure in found]


_SINCE = click.option(
    "--since",
    "date",
    type=click.DateTime(["%Y-%m-%d"]),
    help="Count only changes that ended on or after this day, in UTC.",
)


@measure.command("list", context_settings=_SETTINGS)
@_SINCE
@universal
def measure_list(options: Options, date: datetime | None) -> None:
    """List the indicators: name, stage, kind, value, count, note, title.

    Values are worked out from the commits on main as last fetched, and from the
    closed pull requests GitHub holds. The count is how many changes a value is
    from.
    """
    found = _limited(_measures(options), date)
    _emit(
        output.listing(
            found,
            line=text.measure_line,
            identifier=lambda m: m.indicator.name,
            document=data.measure,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@measure.command("show", context_settings=_SETTINGS)
@click.argument("name")
@_SINCE
@universal
def measure_show(options: Options, name: str, date: datetime | None) -> None:
    """Show the changes behind one value: what, its number, and the day it ended.

    For eval-pass-rate it shows every run in the record, so it can show more
    than the value is over.
    """
    names = [i.name for i in INDICATORS]
    if name not in names:
        raise _fail(
            f"no measure '{name}'. The measures are: {', '.join(names)}", NO_TARGET
        )
    found = _limited(_measures(options), date)
    [measure] = [m for m in found if m.indicator.name == name]
    if measure.missing:
        reason = f"{name} has no value: {measure.missing}"
        if measure.missing == SHALLOW:
            click.echo(text.warning(reason), err=True)
        else:
            _note(options, reason)
    unit = measure.unit
    _emit(
        output.listing(
            measure.shown,
            line=lambda change: text.change_line(change, unit),
            identifier=lambda change: change.what,
            document=data.change,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _cases(options: Options, root: Path) -> tuple[list[evals.Case], int]:
    """Read the eval cases, say what is wrong with each that is not one.

    Give the cases, and how many files were not.
    """
    found, broken = [], 0
    for name, written in files.named_texts(root / evals.FOLDER, ".toml"):
        case = evals.read(name, written)
        if isinstance(case, str):
            click.echo(text.warning(f"{evals.FOLDER}/{name}.toml: {case}"), err=True)
            broken += 1
        else:
            found.append(case)
    return found, broken


@cli.group("eval", context_settings=_SETTINGS)
def eval_() -> None:
    """A real task replayed, to see whether the agent still does it."""


@eval_.command("list", context_settings=_SETTINGS)
@universal
def eval_list(options: Options) -> None:
    """List the eval cases: name, starting commit, checks, first line of the prompt."""
    root, _ = _repository(options)
    found, broken = _cases(options, root)
    _emit(
        output.listing(
            found,
            line=text.case_line,
            identifier=lambda case: case.name,
            document=data.case,
            as_json=options.json,
            quiet=options.quiet,
        )
    )
    if broken:
        raise click.exceptions.Exit(FAILED)


_RUN_SECONDS = 3600
_CHECK_SECONDS = 1800


def _run_check(line: str, folder: Path, env: dict[str, str]) -> evals.Checked:
    """Run one check line in a copy."""
    status, lines, why = copies.run(["sh", "-c", line], folder, env, _CHECK_SECONDS)
    return evals.Checked(line, status, why, " ".join(lines)[-evals.TAIL :])


def _failing(folder: Path, case: evals.Case, env: dict[str, str]) -> str:
    """Run a case's checks in a copy; say which failed first, or nothing."""
    for line in case.checks:
        if why := evals.check_failure(_run_check(line, folder, env)):
            return why
    return ""


def _whole(copy: Path, source: Path) -> None:
    """End the command when a copy lacks part of the history of its source."""
    why = evals.incomplete_copy(
        copies.connected(copy), copies.history(source), copies.history(copy)
    )
    if why:
        raise _fail(why, FAILED)


def _replay(
    root: Path,
    case: evals.Case,
    limit: float,
    plugin: str,
    model: str,
    keep: bool,
    append: Callable[[evals.Outcome], None],
) -> evals.Outcome:
    """Run one case in copies of its own, and judge what the run left.

    A first copy shows the programs the checks name are there and the checks do
    not pass untouched. A second is run in. A third is never touched, and says
    what the second started as.

    The outcome is given to `append` before the copies are removed. So is the one
    of a run interrupted after its program started and before that. The copies are
    removed, or with `keep` left and named, also when it is interrupted.
    """
    env = evals.environment(os.environ)
    up, written, named = False, False, False
    printed: list[str] = []

    def started() -> None:
        nonlocal up
        up = True

    def heard(line: str) -> str | None:
        printed.append(line)
        return evals.isolation_problem(line)

    def recorded(outcome: evals.Outcome) -> evals.Outcome:
        nonlocal written
        # Held: the line is written and noted, or neither.
        with copies.held():
            append(outcome)
            written = True
        return outcome

    def refused(why: str) -> evals.Outcome:
        return recorded(evals.Outcome(case.name, evals.Result.REFUSED, 0.0, why))

    folders: list[Path] = []

    def folder() -> Path:
        # Held: a folder that was made is one that is removed.
        with copies.held():
            folders.append(copies.new_folder())
        return folders[-1]

    def left() -> bool:
        # Until the three are named none holds a copy, so none of them is kept.
        return keep and named

    def remove() -> None:
        with copies.held():
            for made in folders:
                copies.remove_folder(made)

    graded = {}
    for path in case.grading:
        content = copies.file_bytes(root, case.graded_at, path)
        if content is None:
            return refused(f"{path} is not at {case.graded_at[:7]} in this repository")
        graded[path] = content
    try:
        try:
            try:
                clean, untouched, ran = (folder() for _ in range(3))
                named = True
                if not copies.make_copy(root, case.start, clean):
                    return refused(
                        f"{case.start[:7]} could not be had from this repository"
                    )
                for name in ("settings.json", "settings.local.json"):
                    problem = evals.settings_problem(
                        files.read_text(clean / ".claude" / name)
                    )
                    if problem:
                        return refused(problem)
                copies.copy_folder(clean, untouched)
                _whole(untouched, clean)
                if not copies.write_files(untouched, graded):
                    return refused("a grading file would be written outside the copy")
                programs = evals.program_names(case.checks, str(untouched))
                found = copies.present([n for n, _ in programs], untouched, env)
                if why := evals.missing_refusal(programs, found):
                    return refused(why)
                checked = [_run_check(line, untouched, env) for line in case.checks]
                if why := evals.untouched_refusal(checked):
                    return refused(why)
                copies.copy_folder(clean, ran)
                _whole(ran, clean)
                before = copies.manifest(ran)
                argv = evals.command(copies.program(root), case, plugin, limit, model)
                status, lines, stopped = copies.run(
                    argv,
                    ran,
                    env,
                    _RUN_SECONDS,
                    heard,
                    started,
                    descendants=evals.descendants,
                )
                # A run that was stopped may not have handed over every line.
                printed[:] = lines
                if keep:
                    copies.write_lines(Path(f"{ran}.jsonl"), lines)
                if over := evals.cut_short(case.name, status, stopped, lines, limit):
                    return recorded(over)
                how = evals.ended(lines)

                def finished(why: str = "") -> evals.Outcome:
                    return recorded(evals.finished(case.name, how, limit, why))

                after = copies.manifest(ran)
                ignored = copies.ignored(clean, evals.added(before, after))
                # What git would ignore is not judged, so it must not be there to
                # steer a check either.
                copies.remove_files(ran, sorted(ignored))
                changed = evals.changed_files(before, after, ignored)
                if why := evals.disallowed(changed, case.may_change):
                    return finished(why)
                copies.restore_git(ran, clean)
                _whole(ran, clean)
                if not copies.write_files(ran, graded):
                    return finished("a grading file would be written outside the copy")
                if why := _failing(ran, case, env):
                    return finished(evals.with_error(why, how.error))
                return finished()
            except KeyboardInterrupt:
                # Only the first signal raises, so nothing stops this.
                if up and not written:
                    how = evals.ended(printed)
                    recorded(evals.interrupted(case.name, how.cost, limit, how.model))
                if up and keep:
                    with contextlib.suppress(OSError):
                        copies.write_lines(Path(f"{ran}.jsonl"), printed)
                raise
        finally:
            if left():
                kept = text.kept_copies(case.name, ran, clean, untouched)
                # A failed write must not take the place of an interrupt.
                with contextlib.suppress(OSError):
                    click.echo(text.warning(kept), err=True)
            else:
                remove()
    except KeyboardInterrupt:
        # The signal can land before `remove` holds it.
        if not left():
            remove()
        raise


def _plugin(root: Path, given: Path | None) -> str:
    """Give the folder of the plugin a run is given."""
    if given is not None:
        return str(given.resolve())
    own = root / "plugins" / "asdlc"
    if files.has_file(own / ".claude-plugin" / "plugin.json"):
        return str(own.resolve())
    if found := evals.installed_plugin(copies.installed_record()):
        return found
    raise _fail("no installed asdlc plugin was found: give --plugin-dir", FAILED)


def _checkout_commit(plugin: Path) -> str:
    """Give the commit of the checkout a plugin's folder is in; empty outside one."""
    # The test plugins/asdlc/scripts/install makes of a checkout.
    root = plugin.parent.parent
    if files.has_file(root / "pyproject.toml") and files.is_folder(
        root / "src" / "asdlc"
    ):
        return git.head(root)
    return ""


@eval_.command("start", context_settings=_SETTINGS)
@click.argument("name", required=False)
@click.option("--runs", type=click.IntRange(1), default=1, help="Runs of each case.")
@click.option(
    "--threshold",
    type=click.FloatRange(0, 1),
    default=1.0,
    help="The share of runs that must pass, from 0 to 1.",
)
@click.option(
    "--max-cost-usd",
    "ceiling",
    type=click.FloatRange(0),
    default=evals.CEILING,
    help="No run starts that could take the total past this.",
)
@click.option("--model", default="", help="The model to run, when not the default.")
@click.option(
    "--plugin-dir",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="The plugin a run is given.",
)
@click.option("--keep", is_flag=True, help="Leave each run's copy and its output.")
@universal
@copies.interruptible()
def eval_start(
    options: Options,
    name: str | None,
    runs: int,
    threshold: float,
    ceiling: float,
    model: str,
    plugin_dir: Path | None,
    keep: bool,
) -> None:
    """Run the eval cases, or one, each in an isolated copy. This spends money.

    One line for each run: case, verdict, cost, why. The pass rate goes to stderr.
    """
    root, _ = _repository(options)
    found, broken = _cases(options, root)
    if name is not None:
        found = [case for case in found if case.name == name]
    if not found:
        which = f"no eval case '{name}'" if name else "no eval case"
        raise _fail(f"{which} under {evals.FOLDER}", NO_TARGET)
    plugin = _plugin(root, plugin_dir)
    outcomes, spent = [], 0.0
    began, asked = time.time(), len(found) * runs
    version = evals.plugin_version(Path(plugin).name, _checkout_commit(Path(plugin)))

    def append(outcome: evals.Outcome) -> None:
        # Written as each run ends, so money spent is on record if this is stopped.
        line = evals.recorded(
            evals.Run(
                began,
                asked,
                int(time.time()),
                outcome.case,
                outcome.verdict,
                outcome.cost,
                outcome.why,
                outcome.model or model,
                version,
            )
        )
        copies.append_line(root / evals.RECORD, line)

    def told(outcome: evals.Outcome) -> None:
        outcomes.append(outcome)
        _emit(
            output.listing(
                [outcome],
                line=text.outcome_line,
                identifier=lambda o: o.case,
                document=data.outcome,
                as_json=options.json,
                quiet=options.quiet,
            )
        )

    for case in [case for case in found for _ in range(runs)]:
        if any(
            o.case == case.name and o.verdict is evals.Result.REFUSED for o in outcomes
        ):
            continue
        limit = evals.run_limit(spent, ceiling)
        if limit is None:
            skipped = evals.Outcome(
                case.name, evals.Result.NOT_RUN, 0.0, "the ceiling is reached"
            )
            append(skipped)
            told(skipped)
            continue
        outcome = _replay(root, case, limit, plugin, model, keep, append)
        spent += outcome.cost
        told(outcome)
    if not copies.ignores(root, evals.RECORD):
        click.echo(
            text.warning(f"git does not ignore {evals.RECORD}: add it to .gitignore"),
            err=True,
        )
    share = evals.rate(outcomes, asked)
    passed = sum(o.verdict is evals.Result.PASSED for o in outcomes)
    click.echo(
        f"passed {passed} of {asked} ({share:.0%}), spent ${spent:.2f}",
        err=True,
    )
    if spent > ceiling:
        click.echo(
            text.warning(f"that is more than the ${ceiling:.2f} ceiling"), err=True
        )
    if share < threshold or broken:
        raise click.exceptions.Exit(FAILED)


@eval_.command("show", context_settings=_SETTINGS)
@universal
def eval_show(options: Options) -> None:
    """Show the pass rate over time, a line for each `eval start` recorded here.

    Each is: when, rate, passed of asked, cost, models, plugin versions.
    """
    root, _ = _repository(options)
    _emit(
        output.listing(
            evals.suites(_recorded(root)),
            line=text.suite_line,
            identifier=lambda suite: str(suite.at),
            document=data.suite,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@eval_.command("new", context_settings=_SETTINGS)
@click.argument("name")
@click.option("--pr", "number", type=int, required=True, help="A merged pull request.")
@universal
def eval_new(options: Options, name: str, number: int) -> None:
    """Write an eval case from a merged pull request, for a person to read over."""
    if not scaffold.well_named(name):
        raise click.UsageError(f"'{name}' is not lowercase words joined by hyphens")
    _fetched(options, must=False)
    root, ref = _repository(options)
    checks = build.check_lines(git.file_at(root, ref, build.CHECKS))
    if not checks:
        raise _fail(
            f"main has no {build.CHECKS}, so there is nothing to judge a run by",
            FAILED,
        )
    read = github.merged_pull(root, number)
    if read is None:
        raise _fail(
            f"{github.program(root)} gave no merged pull request {number}", NO_TARGET
        )
    branch, title, body, merge = read
    left = git.left_at(root, merge)
    if left is None:
        raise _fail(
            f"the merge of pull request {number} is not in this clone as a merge "
            "commit, so the commit it started from cannot be told",
            FAILED,
        )
    found = evals.span(
        left,
        merge,
        git.commit_at(root, f"{merge}^2"),
        git.merge_bases(root, merge),
        git.merged_parents(root, merge),
        git.first_parents_since(root, merge, left),
    )
    if isinstance(found, str):
        raise _fail(found, FAILED)
    start = found.start
    task = None
    if branch.startswith("task/"):
        slug, _, folder = branch.removeprefix("task/").partition("/")
        document = scaffold.path(Kind.TASK, slug, folder)
        task, undecodable = git.utf8_at(root, start, document)
        if undecodable:
            raise _fail(f"{document} at {start[:7]} is not UTF-8 text", FAILED)
    changed = git.changes_between(root, found.before, found.after)
    pull = evals.Merged(number, branch, title, body, start, found.after, changed, task)
    path = f"{evals.FOLDER}/{name}.toml"
    written = evals.written(evals.drafted(name, pull, checks))
    if not files.write_new(root / path, written):
        raise _fail(f"{path} is there already", FAILED)
    click.echo(json.dumps(path) if options.json else path)


@cli.group(context_settings=_SETTINGS)
def document() -> None:
    """An intent, spec, plan or task file under intent/."""


@document.command("check", context_settings=_SETTINGS)
@click.argument("intent", required=False)
@universal
def document_check(options: Options, intent: str | None) -> None:
    """Find everything wrong in and between the documents.

    The target is one intent's slug. Without it, every document is checked.
    Prints one finding per line: path, rule, message. Prints nothing when clean.
    """
    _refuse_root(options)
    documents, found = _checked(options.root)
    _note(options, f"read {len(documents)} documents under {options.root}/intent")
    if intent is not None:
        slugs = known_slugs(documents, found)
        if intent not in slugs:
            raise _fail(
                f"no intent '{intent}'. The intents are: {', '.join(slugs)}", NO_TARGET
            )
        found = about(found, intent)
    _emit(
        output.listing(
            found,
            line=text.finding_line,
            identifier=lambda f: f.path,
            document=data.finding,
            as_json=options.json,
            quiet=options.quiet,
        )
    )
    if found:
        raise click.exceptions.Exit(FAILED)


@document.command("list", context_settings=_SETTINGS)
@universal
def document_list(options: Options) -> None:
    """List the documents on main: path, kind, title."""
    _fetched(options, must=False)
    documents, found, ref = _remote_library(options)
    _name_unreadable(found, ref)
    _emit(
        output.listing(
            documents,
            line=text.document_line,
            identifier=lambda d: d.path,
            document=data.document,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _known(
    read: Accepted, documents: Sequence[Document], written: Iterable[str]
) -> marks.Known:
    """Find what the texts can point at, asking GitHub where the pages are.

    GitHub is asked for the pull requests the texts name and no others.
    """
    if read.at is None:
        return marks.Known(documents)
    root, ref = read.at
    page = github.page(root)
    named = {number for each in written for number in marks.pulls_named(each)}
    pulls = github.pull_pages(root, named) if page else {}
    if page is None or None in pulls.values():
        click.echo(text.links_left_out(github.program(root)), err=True)
    return marks.Known(
        documents,
        marks.file_pages(page, read.prefix, git.paths_on(root, ref)) if page else {},
        {number: link for number, link in pulls.items() if link},
    )


@document.command("show", context_settings=_SETTINGS)
@click.argument("path")
@universal
def document_show(options: Options, path: str) -> None:
    """Show one document on main, as it is written.

    The target is its path, such as intent/<slug>/spec.md. With --json it comes
    with its marks and links: where each starts and ends, its kind, and what it
    points at.
    """
    _fetched(options, must=False)
    read = _accepted(options)
    documents, _ = library(read.texts, unreadable=read.unreadable)
    match = next((d for d in documents if d.path == path), None)
    if match is None:
        if path in dict(read.unreadable):
            raise _fail(f"{path} cannot be read", FAILED)
        raise _fail(
            f"no document '{path}' on main. 'asdlc document list' lists them",
            NO_TARGET,
        )
    written = dict(read.texts)[path]
    spans: tuple[marks.Span, ...] = ()
    if options.json and not options.quiet:
        spans = marks.spans(path, written, _known(read, documents, [written]))
    _emit(
        output.single(
            text=written.removesuffix("\n"),
            identifier=path,
            document=data.document_in_full(match, written, spans),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@cli.group(context_settings=_SETTINGS)
def intent() -> None:
    """What someone wants, in their words: the first document of a change."""


@intent.command("list", context_settings=_SETTINGS)
@universal
def intent_list(options: Options) -> None:
    """List the intents: slug, stage, parent, title."""
    documents, found = _library(options)
    _warn_of(found)
    _emit(
        output.listing(
            intents(documents, _tasks(options, documents), _changed(options)),
            line=text.intent_line,
            identifier=lambda i: i.slug,
            document=data.intent,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@intent.command("show", context_settings=_SETTINGS)
@click.argument("slug")
@universal
def intent_show(options: Options, slug: str) -> None:
    """Show one intent in full, with the tasks under it and their states."""
    documents, found = _library(options)
    _warn_of(found)
    known = intents(documents, _tasks(options, documents), _changed(options))
    match = next((i for i in known if i.slug == slug), None)
    if match is None:
        slugs = ", ".join(i.slug for i in known)
        raise _fail(f"no intent '{slug}'. The intents are: {slugs}", NO_TARGET)
    _emit(
        output.single(
            text=text.intent_record(match),
            identifier=match.slug,
            document=data.intent(match),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@intent.command("new", context_settings=_SETTINGS)
@click.argument("slug")
@click.option("--author", help="Who asked for this. Defaults to git's user.name.")
@click.option("--parent", help="The intent this one was handed over from.")
@click.option("--title", default="", help="What is wanted, in a few words.")
@universal
def intent_new(
    options: Options, slug: str, author: str | None, parent: str | None, title: str
) -> None:
    """Start an intent on its own branch. Prints the file it wrote.

    The target is the new intent's slug: lowercase words joined by hyphens.
    The branch's first commit is an empty one, so git holds when the intent began.
    """
    _refuse_nested_root(options)
    slug, task = _split(slug)
    if task is not None:
        raise click.UsageError("an intent is named by a slug alone")
    root, ref = _repository(options)
    on_main = git.documents_on(root, ref)
    for named in (slug, parent):
        if named and (reason := closed(named, on_main)):
            raise _fail(f"cannot start intent '{slug}': {reason}", FAILED)
    author = author or git.user_name(root)
    if not author:
        raise click.UsageError("no --author given, and git has no user.name")
    fields: dict[str, str | tuple[str, ...]] = {"author": author}
    if parent:
        fields["parent"] = parent
    branch = f"intent/{slug}"
    with _putting_back(root, branch):
        _on_branch(root, ref, branch)
        _record_start(root, ref, slug, branch)
        relative = _write(root, ref, Kind.INTENT, slug, None, branch, fields, title)
    _print_written(options, relative, branch)


@intent.command("close", context_settings=_SETTINGS)
@click.argument("slug")
@click.option("--author", help="Who asked for this. Defaults to git's user.name.")
@universal
def intent_close(options: Options, slug: str, author: str | None) -> None:
    """Start the closing of an intent on its own branch. Prints the file it wrote.

    The target is the intent's slug. Its intent must be on main and not closed.
    The open pull requests on the intent's branches are named on stderr. Nothing
    is committed or pushed: the intent is closed when a person merges the closing.
    """
    slug, task = _split(slug)
    if task is not None:
        raise click.UsageError("an intent is named by a slug alone")
    root, ref = _repository(options)
    branch = f"close/{slug}"
    # Asked here because `_on_branch` does not ask for a branch that exists.
    reason = waiting(branch, git.documents_on(root, ref))
    if reason is not None:
        raise _fail(f"cannot close intent '{slug}': {reason}", FAILED)
    author = author or git.user_name(root)
    if not author:
        raise click.UsageError("no --author given, and git has no user.name")
    with _putting_back(root, branch):
        _on_branch(root, ref, branch)
        documents, found = _read_checkout(root)
        _refuse_unreadable(found, slug, f"close intent '{slug}'")
    title = _title_in(documents, slug)
    fields = {"author": author}
    relative = _write(root, ref, Kind.CLOSED, slug, None, branch, fields, title)
    _print_written(options, relative, branch)
    pulls = _pulls(root)
    if pulls is None:
        click.echo(text.unlisted_pulls(slug), err=True)
        return
    for still_open in of_intent(slug, pulls):
        click.echo(text.open_pull_line(still_open), err=True)


@cli.group(context_settings=_SETTINGS)
def spec() -> None:
    """An intent's requirements and design."""


@spec.command("new", context_settings=_SETTINGS)
@click.argument("slug")
@click.option("--title", default="", help="Defaults to the intent's title.")
@universal
def spec_new(options: Options, slug: str, title: str) -> None:
    """Start an intent's spec on its own branch. Prints the file it wrote.

    The target is the intent's slug. Its intent must be on main.
    """
    _refuse_nested_root(options)
    slug, task = _split(slug)
    if task is not None:
        raise click.UsageError("a spec belongs to an intent: give its slug alone")
    root, ref = _repository(options)
    _fetched(options, must=False)
    branch = f"spec/{slug}"
    with _putting_back(root, branch):
        _on_branch(root, ref, branch)
        title = title or _title_of(root, slug)
        relative = _write(root, ref, Kind.SPEC, slug, None, branch, {}, title)
    _print_written(options, relative, branch)


@spec.command("set", context_settings=_SETTINGS)
@click.argument("slug")
@click.option(
    "--policy",
    "names",
    multiple=True,
    help="A policy the spec applied. Repeats. With none, the list is empty.",
)
@universal
def spec_set(options: Options, slug: str, names: tuple[str, ...]) -> None:
    """Write the policies a spec applied into it. Prints the file's path.

    The target is the intent's slug. Its spec must not be on main yet.
    """
    slug, task = _split(slug)
    if task is not None:
        raise click.UsageError("a spec belongs to an intent: give its slug alone")
    root, ref = _repository(options)
    relative = scaffold.path(Kind.SPEC, slug)
    listed, undecodable = files.read_utf8(root / policies.PATH)
    spec, spec_undecodable = files.read_exact(root / relative)
    decided = policies.spec_set(
        slug,
        spec,
        relative in git.documents_on(root, ref),
        listed,
        names,
        list_undecodable=undecodable,
        spec_undecodable=spec_undecodable,
    )
    if isinstance(decided, policies.Refusal):
        raise _fail(decided.reason, NO_TARGET if decided.no_spec else FAILED)
    files.write_exact(root / relative, decided)
    _note(options, f"wrote {relative}")
    click.echo(json.dumps(relative) if options.json else relative)


@cli.group(context_settings=_SETTINGS)
def plan() -> None:
    """How an intent, or one of its tasks, gets built."""


@plan.command("new", context_settings=_SETTINGS)
@click.argument("target")
@click.option("--title", default="", help="Defaults to the intent's title.")
@universal
def plan_new(options: Options, target: str, title: str) -> None:
    """Start a plan. Prints the file it wrote.

    The target is an intent's slug, for the intent's plan on its own branch; or
    <slug>/<task>, for a task's own plan on that task's branch. Run on
    change/<slug>, the intent's plan is written there.
    """
    _refuse_nested_root(options)
    slug, task = _split(target)
    root, ref = _repository(options)
    branch = plan_branch(slug, task, git.current_branch(root))
    _fetched(options, must=False)
    if branch == f"change/{slug}":
        # The checkout is on it already, so `_on_branch` would ask nothing.
        reason = waiting(branch, git.documents_on(root, ref))
        if reason is not None:
            raise _fail(reason, FAILED)
    with _putting_back(root, branch):
        _on_branch(root, ref, branch)
        if not title and task is None:
            title = _title_of(root, slug)
        relative = _write(root, ref, Kind.PLAN, slug, task, branch, {}, title)
    _print_written(options, relative, branch)


@cli.group(context_settings=_SETTINGS)
def task() -> None:
    """One piece of an intent's plan, built on its own branch."""


@task.command("list", context_settings=_SETTINGS)
@click.argument("intent", required=False)
@universal
def task_list(options: Options, intent: str | None) -> None:
    """List the tasks: id, state, size, step, title.

    The target is one intent's slug. Without it, every intent's tasks are listed.
    The tasks are those on the remote's main, read after a fetch.
    """
    _fetched(options, must=False)
    documents, found, read_at = _remote_library(options)
    _warn_of(found, read_at)
    rows = _tasks(options, documents)
    if intent is not None:
        slugs = sorted({d.slug for d in documents})
        if intent not in slugs:
            raise _fail(
                f"no intent '{intent}'. The intents are: {', '.join(slugs)}", NO_TARGET
            )
        rows = tuple(row for row in rows if row.slug == intent)
    _emit(
        output.listing(
            rows,
            line=text.task_line,
            identifier=lambda t: t.id,
            document=data.task,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@task.command("show", context_settings=_SETTINGS)
@click.argument("id")
@universal
def task_show(options: Options, id: str) -> None:
    """Show one task in full. The target is <slug>/<task>.

    The task is read from the remote's main, after a fetch.
    """
    _fetched(options, must=False)
    documents, found, read_at = _remote_library(options)
    _warn_of(found, read_at)
    match = next((row for row in _tasks(options, documents) if row.id == id), None)
    if match is None:
        raise _fail(
            f"no task '{id}'. Ids look like <slug>/<task>. List them: asdlc task list",
            NO_TARGET,
        )
    _emit(
        output.single(
            text=text.task_record(match),
            identifier=match.id,
            document=data.task(match),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@task.command("start", context_settings=_SETTINGS)
@click.argument("id")
@click.option("--resume", is_flag=True, help="Pick up a task that is started already.")
@universal
def task_start(options: Options, id: str, resume: bool) -> None:
    """Start a task. Prints its branch and the link of its pull request.

    The target is <slug>/<task>. The checkout the command is run in moves to
    the branch task/<slug>/<task>, made from the remote's main. The branch is
    pushed, which claims the task, and a draft pull request is opened for it.

    Only a task that reads as ready on the remote is started, in a checkout
    with nothing uncommitted. When the start fails part way, the checkout is
    put back where it was.

    With --resume the task is one that is started already, and the checkout
    moves to its branch as the remote has it. A draft pull request is opened
    when the branch has none, and one that was ready is made a draft again.
    A local branch with work on it is kept, and the remote's branch is merged
    into it. When that merge conflicts it is left for you to finish: the files
    in conflict are printed and the command exits 1. Resolve them, commit the
    merge, and run it again. When the merge fails and none is left to finish,
    the command exits 1 and the pull request is left a draft. What git changed
    before it stopped can be left uncommitted: each path is named, and none is
    removed or restored. The checkout goes back where it was unless git will
    not switch with those changes there.
    """
    _, name = _split(id)
    if name is None:
        raise click.UsageError("a task is named <slug>/<task>")
    root = _top(options)
    _brought_in(root, id, _fetched(options, must=True))
    found = read_start(root, id)
    documents, findings = library(found.texts, unreadable=found.unreadable_documents)
    _note(options, f"read {len(documents)} documents at {git.REMOTE_MAIN}")
    _warn_of(findings, git.REMOTE_MAIN)
    decide = build.resume if resume else build.start
    decided = decide(id, found, documents)
    if isinstance(decided, build.Refused):
        _conflicts(options, decided.files)
        raise _fail(decided.reason, _STOPS[decided.stop])
    position = git.position(root)
    branch = decided.task.branch
    # A start or a resume moves a branch that was there already, so where it was
    # is noted.
    was = ""
    if decided.reuse:
        was = git.commit_at(root, f"refs/heads/{branch}")
    try:
        if isinstance(decided, build.Start):
            link, merged, failure = _carry_out(root, decided), True, None
        else:
            link, merged, failure = _carry_on(root, decided)
    except BaseException:
        _put_back(root, position, branch, made=not decided.reuse, commit=was)
        raise
    if failure is not None:
        _put_back(root, position, branch, made=not decided.reuse, commit=was)
        paths, said = git.uncommitted(root)
        raise _fail(build.failed_merge(branch, failure, paths, said), FAILED)
    if not merged:
        left = git.conflicts(root)
        _conflicts(options, left)
        raise _fail(build.unmerged(branch, left, found=False), FAILED)
    _emit(
        output.single(
            text=f"{branch}\t{link}",
            identifier=branch,
            document=data.started(branch, link),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _merge_in(options: Options, root: Path, branch: str, ref: str, name: str) -> None:
    """Merge a ref the branch lacks. A merge that does not end cleanly is left.

    A push under a lease can write over the remote, so a merge that git calls
    clean has to have brought the ref in: `--no-commit` and `--squash` in git's
    configuration both exit 0 without doing so.
    """
    if not git.lacks(root, "HEAD", ref):
        return
    done = git.merge(root, ref)
    merged = done.ok
    if merged and not git.lacks(root, "HEAD", ref):
        return
    if merged:
        raise _fail(text.merged_uncommitted(name, branch), FAILED)
    if not git.merging(root):
        _say(done.err)
        raise _fail(f"git would not merge {name} into '{branch}'", FAILED)
    left = git.conflicts(root)
    _conflicts(options, left)
    raise _fail(build.unmerged(branch, left, found=False, source=name), FAILED)


def _guarded(options: Options, root: Path, branch: str) -> tuple[str, ...]:
    """Refuse a branch that changes nothing, or a file the guard denies.

    A diff that failed is refused too. Give the files the guard marks.
    """
    changed, said = git.changed_since(root, git.REMOTE_MAIN)
    on_main = git.documents_on(root, git.REMOTE_MAIN)
    found = stopping(branch, git.REMOTE_MAIN, changed, said, on_main)
    for ruling in found.denied:
        click.echo(text.ruling_line(ruling), err=True)
    if found.refused:
        raise _fail(found.refused, FAILED)
    return found.marks


def _comment(
    root: Path,
    commit: str,
    results: tuple[tuple[str, int, str], ...],
    left: tuple[str, ...],
    marks: tuple[str, ...],
    message: str,
    broken: tuple[str, ...],
) -> str:
    """Word the comment with local paths replaced and the outputs cut to fit."""
    main = str(git.main_checkout(root))
    outputs = [printed for _, _, printed in results]
    for spelled in files.home_spellings():
        outputs = [build.stand_ins(out, str(root), main, spelled) for out in outputs]
    span = f"{git.REMOTE_MAIN}..{commit}"
    marked = tuple(
        (path, tuple(map(build.clipped, git.messages(root, span, path))))
        for path in marks
    )

    def worded(printed: Sequence[str]) -> str:
        rows = [
            (line, status, out)
            for (line, status, _), out in zip(results, printed, strict=True)
        ]
        return pull.comment(commit, rows, left, marked, message, broken)

    return build.sized(outputs, worded)


def _push(root: Path, branch: str, commit: str, expected: str) -> None:
    """Push a task's branch, leased on the commit the remote's was read at."""
    lost = build.dropped(branch, git.lacks(root, commit, expected))
    if lost is not None:
        raise _fail(lost, FAILED)
    pushed = git.push(root, branch, commit, expected)
    refused = build.untaken(pushed.out, branch, pushed.ok, pushed.err)
    if refused is not None:
        raise _fail(refused, FAILED)


def _faults(
    root: Path, task: Task, expected: str
) -> tuple[tuple[build.Commit, ...], tuple[str, ...]]:
    """Give the branch's commits, and those at fault that the remote has already.

    One at fault that is not on the remote yet can still be made again, so it is
    refused here.
    """
    span = f"{git.REMOTE_MAIN}..HEAD"
    made = tuple(build.Commit(*row) for row in git.commits(root, span))
    local = {row[0] for row in git.commits(root, f"{expected}..HEAD")}
    found = build.faults(task.size, task.has_plan, made, task.slug, task.name)
    refused = [build.named(one) for one in found if one.commit.id in local]
    if refused:
        raise _fail(
            f"cannot stop {task.id}: {'; '.join(refused)}. Make the commit again",
            FAILED,
        )
    return made, tuple(map(build.named, found))


def _stopped(options: Options, link: str, word: str) -> None:
    """Print what `task stop` made of a pull request."""
    _emit(
        output.single(
            text=f"{link}\t{word}",
            identifier=link,
            document=data.stopped(link, word),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _mark(root: Path, theirs: Pull, outcome: build.Outcome) -> None:
    """Make the pull request ready or a draft, when it is not that already."""
    draft = outcome is build.Outcome.DRAFT
    # Read again: the checks can take minutes, and a person can change it.
    listed = _pulls(root) or ()
    now = next((one for one in listed if one.number == theirs.number), None)
    if not build.must_mark(outcome, now):
        if now is None:
            raise _fail(
                f"the pull request {theirs.link} could not be read again, so it "
                "is not marked ready",
                FAILED,
            )
        return
    done_ = github.set_ready(root, theirs.number, ready=not draft)
    if done_.ok:
        return
    if done_.err:
        click.echo(done_.err, err=True)
    what = "made a draft again" if draft else "marked ready"
    raise _fail(
        f"the pull request {theirs.link} could not be {what}. Do that on GitHub",
        FAILED,
    )


@task.command("stop", context_settings=_SETTINGS)
@click.argument("id")
@click.option("--message", default="", help="Text to add to the comment.")
@universal
def task_stop(options: Options, id: str, message: str) -> None:
    """Run the checks on a started task, push it, and mark it ready or draft.

    The target is <slug>/<task>, and the checkout has to be on its branch with
    nothing uncommitted. The remote's branch and main are merged in first. The
    checks are the lines of .asdlc/checks on the remote's main. What they printed
    is added to the pull request as a comment. Prints the link and `ready` or
    `draft`, and exits 1 for a draft. For a task of size 8 whose branch holds
    only its plan, no check is run and it prints `plan`.
    """
    _, name = _split(id)
    if name is None:
        raise click.UsageError("a task is named <slug>/<task>")
    if len(message) > build.MESSAGE_LIMIT:
        raise click.UsageError(
            f"--message is {len(message)} characters, and the most is "
            f"{build.MESSAGE_LIMIT}"
        )
    root = _top(options)
    _brought_in(root, id, _fetched(options, must=True))
    found = read_start(root, id)
    documents, findings = library(found.texts, unreadable=found.unreadable_documents)
    _warn_of(findings, git.REMOTE_MAIN)
    decided = build.stop(id, found, documents)
    if isinstance(decided, build.Refused):
        _conflicts(options, decided.files)
        raise _fail(decided.reason, _STOPS[decided.stop])
    branch, theirs = decided.task.branch, decided.pull
    # Read once, and merged by its id: a fetch from elsewhere in the clone can
    # move the remote's branch, and the push below is leased on this commit.
    expected = git.commit_at(root, f"refs/remotes/origin/{branch}")
    _merge_in(options, root, branch, expected, f"the remote's '{branch}'")
    marks = _guarded(options, root, branch)
    made, broken = _faults(root, decided.task, expected)
    _merge_in(options, root, branch, git.REMOTE_MAIN, "the remote's main")
    commit = git.head(root)
    changed_files, said = git.changed_since(root, git.REMOTE_MAIN)
    if said is not None:
        raise _fail(undiffed(branch, git.REMOTE_MAIN, said), FAILED)
    task_ = decided.task
    if build.plan_only(task_.size, made, changed_files, task_.slug, task_.name):
        _push(root, branch, commit, expected)
        added = github.comment(root, theirs.number, pull.plan_comment(commit, message))
        # A plan is there to be read, so one marked ready by hand is a draft again.
        _mark(root, theirs, build.Outcome.DRAFT)
        if not added.ok:
            if added.err:
                click.echo(added.err, err=True)
            raise _fail(
                f"the comment could not be added to {theirs.link}. The branch is "
                "pushed",
                FAILED,
            )
        _stopped(options, theirs.link, "plan")
        return
    results = tuple((line, *checks.run(line, root)) for line in decided.checks)
    left, said = git.uncommitted(root)
    if said is not None:
        raise _fail(build.unreadable(said), FAILED)
    changed = build.moved(commit, git.head(root))
    if changed is not None:
        raise _fail(changed, FAILED)
    _push(root, branch, commit, expected)
    outcome = build.outcome([status for _, status, _ in results], left, broken)
    body = _comment(root, commit, results, left, marks, message, broken)
    added = github.comment(root, theirs.number, body)
    if not added.ok:
        if added.err:
            click.echo(added.err, err=True)
        if outcome is build.Outcome.DRAFT:
            _mark(root, theirs, outcome)
        raise _fail(
            f"the comment could not be added to {theirs.link}. The branch is pushed",
            FAILED,
        )
    _mark(root, theirs, outcome)
    _stopped(options, theirs.link, str(outcome))
    if outcome is build.Outcome.DRAFT:
        raise click.exceptions.Exit(FAILED)


@task.command("new", context_settings=_SETTINGS)
@click.argument("id")
@click.option(
    "--step", required=True, help="The number of the plan step it is cut from."
)
@click.option("--size", help="By complexity, unknowns and risk: 1, 2, 3, 5 or 8.")
@click.option(
    "--depends", multiple=True, help="Another task of this intent. Repeatable."
)
@click.option("--title", default="", help="What gets built.")
@universal
def task_new(
    options: Options,
    id: str,
    step: str,
    size: str | None,
    depends: tuple[str, ...],
    title: str,
) -> None:
    """Cut a task from a plan step, on the intent's tasks branch. Prints the file.

    The target is <slug>/<task>. What the task delivers is copied from the step.
    """
    _refuse_nested_root(options)
    slug, name = _split(id)
    if name is None:
        raise click.UsageError("a task is named <slug>/<task>")
    root, ref = _repository(options)
    _fetched(options, must=False)
    branch = f"tasks/{slug}"
    with _putting_back(root, branch):
        _on_branch(root, ref, branch)
        documents, found = _read_checkout(root)
        _refuse_unreadable(found, slug, f"cut a task of '{slug}'")
        cut_from = step_of(documents, slug, step)
        if cut_from is None:
            raise click.UsageError(
                f"--step {step} is not a step of intent/{slug}/plan.md"
            )
        delivers = tuple(
            ref_.removeprefix(f"{slug}.") for ref_ in step_delivers(*cut_from)
        )
        fields: dict[str, str | tuple[str, ...]] = {"step": step, "delivers": delivers}
        if depends:
            fields["depends"] = depends
        if size:
            fields["size"] = size
        title = title or cut_from[1].title
        relative = _write(root, ref, Kind.TASK, slug, name, branch, fields, title)
    _print_written(options, relative, branch)


@cli.group(context_settings=_SETTINGS)
def requirement() -> None:
    """One numbered requirement of a spec, as it stands now."""


@requirement.command("list", context_settings=_SETTINGS)
@click.option("--all", "everything", is_flag=True, help="Replaced and retired too.")
@universal
def requirement_list(options: Options, everything: bool) -> None:
    """List the requirements in force: id, state, title."""
    _refuse_root(options)
    rows = [row for row in _requirements(options) if everything or in_default_list(row)]
    _emit(
        output.listing(
            rows,
            line=text.requirement_line,
            identifier=lambda r: r.id,
            document=data.requirement,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@requirement.command("show", context_settings=_SETTINGS)
@click.argument("id")
@universal
def requirement_show(options: Options, id: str) -> None:
    """Show one requirement in full, with what it replaced and what replaced it.

    The target is a requirement id, such as claims-status.R3.
    """
    known = _requirements(options)
    chain = lineage(known, id)
    if not chain:
        raise _fail(
            f"no requirement '{id}'. Ids look like <intent>.R<number>. "
            "List them: asdlc requirement list --all",
            NO_TARGET,
        )
    found = next(row for row in chain if row.id == id)
    _emit(
        output.single(
            text=text.requirement_record(found, chain),
            identifier=found.id,
            document=data.requirement_in_full(found, chain),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@cli.group(context_settings=_SETTINGS)
def policy() -> None:
    """A skill a repository declares that its specs have to follow."""


@policy.command("list", context_settings=_SETTINGS)
@universal
def policy_list(options: Options) -> None:
    """List the policies in use: name, owner."""
    listed, undecodable = files.read_utf8(options.root / policies.PATH)
    declared, found = policies.policies(listed, undecodable)
    if found:
        for finding in found:
            click.echo(text.error(f"{finding.path}: {finding.message}"), err=True)
        raise click.exceptions.Exit(FAILED)
    _emit(
        output.listing(
            [p for p in declared if not p.retired],
            line=text.policy_line,
            identifier=lambda p: p.name,
            document=data.policy,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@cli.group(context_settings=_SETTINGS)
def branch() -> None:
    """A git branch, named for what it adds or builds."""


@branch.command("check", context_settings=_SETTINGS)
@click.argument("name", required=False)
@universal
def branch_check(options: Options, name: str | None) -> None:
    """Judge whether a branch changed only what its documents on main allow.

    The target is a branch. Without it, the current branch is judged.
    Prints one line per file it should not change freely: verdict, path, reason.
    A repository that does not use asdlc is not judged, so nothing is printed.
    """
    root, ref = _repository(options)
    on_main = git.documents_on(root, ref)
    used = _uses_asdlc(root, on_main)
    named = bool(name)
    name = name or git.current_branch(root)
    if not name and used:
        raise click.UsageError("no branch given, and HEAD is not on one")
    if name and not git.has_branch(root, name) and reports_missing(named, used):
        raise _fail(f"no branch '{name}'", NO_TARGET)
    found: tuple[Ruling, ...] = ()
    if used:
        _note(options, f"judging '{name}' against {ref}")
        changed, said = git.changed_since(root, ref, name)
        if said is not None:
            raise _fail(undiffed(name, ref, said), FAILED)
        found = guard(name, changed, on_main)
    _emit(
        output.listing(
            found,
            line=text.ruling_line,
            identifier=lambda r: r.path,
            document=data.ruling,
            as_json=options.json,
            quiet=options.quiet,
        )
    )
    if any(ruling.verdict is Verdict.DENY for ruling in found):
        raise click.exceptions.Exit(FAILED)


def _no_answer(root: Path, what: str) -> click.exceptions.Exit:
    return _fail(f"{github.program(root)} did not give {what}", FAILED)


def _no_item(name: str) -> click.exceptions.Exit:
    return _fail(
        f"no documents wait on a branch '{name}'. 'asdlc branch list' lists the "
        "branches they wait on",
        NO_TARGET,
    )


def _reviewed(root: Path) -> tuple[review.Opened, ...]:
    rows = github.open_rows(root)
    if rows is None:
        raise _no_answer(root, "the open pull requests")
    return review.reviewed(review.Opened(*row) for row in rows)


@branch.command("list", context_settings=_SETTINGS)
@universal
def branch_list(options: Options) -> None:
    """List the branches whose documents wait for a person: branch, kind, state, title.

    Each is an open pull request against main that adds an intent, a spec, a plan,
    tasks or a closing. Its state is `waiting`, or `sent back` until its branch has
    a new commit. Exits 1 when GitHub gives no answer.
    """
    root, _ = _repository(options)
    pulls = _reviewed(root)
    comments = github.comments(root, [pull.number for pull in pulls])
    if comments is None:
        raise _no_answer(root, "the comments on every pull request")
    written = {
        number: [body for _, _, body, _ in each] for number, each in comments.items()
    }
    _emit(
        output.listing(
            review.items(pulls, written),
            line=text.item_line,
            identifier=lambda i: i.pull.branch,
            document=data.item,
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _proposed(
    options: Options, pull: review.Opened, slug: str
) -> tuple[tuple[review.Proposed, ...], tuple[str, ...], tuple[Finding, ...]]:
    """Read what an item changes at its commit: documents, other files and findings."""
    root, ref = _repository(options)
    deadline = _fetched(options, must=True)
    limit = deadline - time.monotonic()
    if not git.fetch_pull(root, pull.number, pull.commit, limit):
        raise _fail(
            f"could not fetch commit {pull.commit} of pull request #{pull.number}. "
            "If its branch has just moved, run this again",
            FAILED,
        )
    changed, said = git.changed_since(root, ref, pull.commit)
    if said is not None:
        raise _fail(undiffed(pull.branch, ref, said), FAILED)
    prefix = _prefix(options, root)
    texts, unreadable = git.document_texts_at(root, pull.commit, prefix)
    listed, undecodable = git.utf8_at(root, pull.commit, f"{prefix}{policies.PATH}")
    documents, findings = library_under_policies(
        texts,
        listed,
        git.skills_on(root, pull.commit, prefix),
        unreadable,
        list_undecodable=undecodable,
    )
    written = dict(texts)
    mine = [d for d in documents if f"{prefix}{d.path}" in changed]
    known = marks.Known(documents)
    if options.json:
        read = Accepted(texts, unreadable, prefix, (root, ref))
        known = _known(read, documents, [written[d.path] for d in mine])
    proposed = tuple(
        review.Proposed(
            d,
            written[d.path],
            marks.spans(d.path, written[d.path], known) if options.json else (),
            git.file_change(root, ref, pull.commit, f"{prefix}{d.path}"),
        )
        for d in mine
    )
    shown = {f"{prefix}{d.path}" for d in mine}
    others = tuple(path for path in changed if path not in shown)
    return proposed, others, about(findings, slug)


def _standing(
    root: Path, name: str
) -> tuple[review.Item, tuple[review.Check, ...], tuple[str, ...]]:
    """Read the item on a branch as it is now, its checks and what blocks its merge.

    Its state is not read, as that is in its comments.
    """
    found = review.find(review.items(_reviewed(root), {}), name)
    if found is None:
        raise _no_item(name)
    number = found.pull.number
    row = github.open_row(root, number)
    if row is None:
        raise _no_answer(root, f"pull request #{number}")
    opened, clean = review.Opened(*row[0]), row[1]
    item = review.find(review.items([opened], {}), name)
    if item is None:
        raise _no_item(name)
    runs = github.check_runs(root, [opened.commit])[opened.commit]
    if runs is None:
        raise _no_answer(root, f"the checks of pull request #{number}")
    checks = review.latest(runs)
    return item, checks, review.blocked(opened.draft, clean, checks)


@branch.command("show", context_settings=_SETTINGS)
@click.argument("name")
@universal
def branch_show(options: Options, name: str) -> None:
    """Show a branch whose documents wait for a person, with all that is in them.

    The target is a branch `asdlc branch list` gives. Prints its newest commit, why
    it cannot be merged, its checks, what is wrong with its documents, every other
    file it changes, each document whole and what changed in an accepted one, and
    the comments. With --json each document has its marks and links.
    """
    root, _ = _repository(options)
    item, checks, blocked = _standing(root, name)
    number = item.pull.number
    comments = github.comments(root, [number])
    if comments is None:
        raise _no_answer(root, f"the comments on pull request #{number}")
    said = tuple(review.Comment(*each) for each in comments[number])
    back = review.sent_back(item.pull.commit, [each.text for each in said])
    documents, others, findings = _proposed(options, item.pull, item.intent)
    shown = review.Opening(
        item=review.stated(item, back),
        documents=documents,
        others=others,
        findings=findings,
        checks=checks,
        comments=said,
        blocked=blocked,
    )
    _emit(
        output.single(
            text=text.opening(shown),
            identifier=name,
            document=data.opening(shown),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


@branch.command("new", context_settings=_SETTINGS)
@click.argument("name")
@universal
def branch_new(options: Options, name: str) -> None:
    """Start a branch from main, once the document it builds on is merged.

    The target is the new branch's name, such as spec/claims-status. Prints it.
    """
    root, ref = _repository(options)
    _fetched(options, must=False)
    reason = waiting(name, git.documents_on(root, ref))
    if reason is not None:
        raise _fail(f"cannot start '{name}': {reason}", FAILED)
    if not git.create_branch_strictly(root, name, ref):
        raise _fail(f"git would not create '{name}'. Does it already exist?", FAILED)
    _note(options, f"created '{name}' from {ref}")
    click.echo(json.dumps(name) if options.json else name)


@branch.command("set", context_settings=_SETTINGS)
@click.argument("name")
@click.option("--message", help="A comment to put on the branch's pull request.")
@click.option(
    "--sent-back", is_flag=True, help="Send the documents back, for that reason."
)
@click.option("--merged", is_flag=True, help="Merge the branch into main.")
@click.option("--commit", help="The commit that was read, which is what is merged.")
@universal
def branch_set(
    options: Options,
    name: str,
    message: str | None,
    sent_back: bool,
    merged: bool,
    commit: str | None,
) -> None:
    """Merge a branch whose documents wait for a person, send it back or comment.

    The target is a branch `asdlc branch list` gives. Prints the link of its pull
    request. One that is sent back reads so until its branch has a new commit.

    With --merged its documents are accepted: they are merged into main. Nothing is
    merged when the branch has moved past --commit, or for any reason `asdlc branch
    show` gives. In Claude Code it is refused until a person allows merges.
    """
    if reason := review.unclear(message, sent_back, merged, commit):
        raise click.UsageError(reason)
    root, _ = _repository(options)
    merge = ""
    if merged:
        item, _, blocked = _standing(root, name)
        if reason := review.unmerged(item.pull.commit, commit or "", blocked):
            raise _fail(f"nothing was merged: {reason}", FAILED)
        done = github.merge(root, item.pull.number, item.pull.commit)
        if not done.ok:
            raise _fail(f"nothing was merged: {done.err}", FAILED)
        merge = done.out
    else:
        found = review.find(review.items(_reviewed(root), {}), name)
        if found is None:
            raise _no_item(name)
        item, body = found, message or ""
        if sent_back:
            body = review.sending_back(body, item.pull.commit)
        posted = github.comment(root, item.pull.number, body)
        if not posted.ok:
            raise _fail(f"the comment was not posted: {posted.err}", FAILED)
    _emit(
        output.single(
            text=item.pull.link,
            identifier=name,
            document=data.answered(item, sent_back, merge),
            as_json=options.json,
            quiet=options.quiet,
        )
    )


def _lint_hook() -> None:
    call = read_file_write(sys.stdin)
    if call is None:
        return
    root = git.repository(files.nearest_folder(call.path))
    relative = files.inside(call.path, root) if root else None
    if root is None or relative is None or not relative.startswith("intent/"):
        return  # not a document, so there is nothing to lint
    _, found = _checked(root)
    _emit(hook_text.lint_feedback(about(found, relative.split("/")[1])))


def _push_facts(root: Path) -> PushFacts:
    """Read what the words of a push do not say."""
    current = git.current_branch(root)
    remotes = git.remotes(root)
    of_current = f"branch.{current}."
    push_remote = git.setting(root, of_current + "pushRemote") if current else ""
    remote = git.setting(root, of_current + "remote") if current else ""
    return PushFacts(
        current,
        branches=git.local_branches(root),
        tags=git.local_tags(root),
        only_remote=remotes[0] if len(remotes) == 1 else "",
        remote_branches={name: git.remote_branches(root, name) for name in remotes},
        remote_push={
            name: git.settings(root, f"remote.{name}.push") for name in remotes
        },
        push_default=git.setting(root, "push.default"),
        remote_push_default=git.setting(root, "remote.pushDefault"),
        branch_push_remote={current: push_remote} if push_remote else {},
        branch_remote={current: remote} if remote else {},
        branch_merge=git.upstreams(root),
    )


def _repository_of(folder: Path) -> Path | None:
    """Give the repository a folder belongs to, git's own folder included.

    A push works from inside `.git`, which has no work tree. It is then the one
    around it, and git's own folder itself when it is not named `.git`.
    """
    root = git.repository(folder)
    inside = None if root else git.git_folder(folder)
    if inside is None:
        return root
    around = git.repository(inside.parent) if inside.name == ".git" else None
    return around or inside


def _unsaid(cwd: Path, push: Push) -> Cause | None:
    """Say why the words of a push do not say what it sends; None when they do."""

    @functools.cache
    def repository(folder: Folder) -> str | None:
        if not folder.known:
            return None
        root = _repository_of(cwd / os.path.expanduser(folder.path))
        return str(root) if root else None

    # A generator, so that no more folders are looked up than the answer needs.
    switches = ((each.command, repository(each.folder)) for each in push.switches)
    here = repository(push.runs_in) if push.runs_in else None
    return unsaid(push.words, push.expansion, here, switches)


def _guard_hook() -> None:
    call = read_shell_command(sys.stdin)
    if call is None:
        return
    found_pushes = push_folders(call.text)
    # `written` is "" for `push_folder`'s answer alone, which is not refused here.
    lost = [
        Lost(push.written, _unsaid(call.cwd, push))
        for push in found_pushes
        if push.unknown
        or (
            push.written
            and not files.is_folder(call.cwd / os.path.expanduser(push.folder))
        )
    ]
    # A generator: nothing of a line that is refused for its folder is read.
    found = refusals(lost, _pushed(call.cwd, found_pushes))
    if found.folder is not None:
        click.echo(hook_text.folder_denial(found.folder, found.causes))
    elif found:
        answer = hook_text.push_denial(found.denied, found.unread, found.causes)
        click.echo(answer)


def _pushed(cwd: Path, pushes: Sequence[Push]) -> Iterator[Pushed]:
    """Read what each push of a line is judged on."""
    # A line that pushes nothing gives no push, so there is nothing to guard.
    for push in pushes:
        if not push.judged:
            continue
        folder = cwd / os.path.expanduser(push.folder)
        # A push that nothing moved is judged as it was before `cd` was followed.
        root = _repository_of(folder) if push.moved else git.repository(folder)
        ref = git.base(root) if root else None
        if root is None or ref is None:
            continue  # no repository or no main, so nothing has been accepted yet
        on_main = git.documents_on(root, ref)
        if not _uses_asdlc(root, on_main):
            continue  # not a repository that uses asdlc, so there is nothing to guard
        cause = _unsaid(cwd, push)
        if cause:
            yield Pushed(cause=cause)  # refused, so nothing of it is read
            continue
        diffs = tuple(
            Diffed(one.name, one.diff, *git.changed_since(root, ref, one.diff))
            for one in judged_push(push.words, _push_facts(root), push.fed)
        )
        yield Pushed(ref, on_main, diffs=diffs)


def _pre_push_hook() -> None:
    lines = read_push_lines(sys.stdin)
    # git runs the hook in the repository. In a bare one, or inside `.git`, there
    # is no work tree, and everything read here is in git's own folder.
    cwd = Path.cwd()
    root = git.repository(cwd) or git.git_folder(cwd)
    ref = git.base(root) if root else None
    if root is None or ref is None:
        return  # no repository or no main, so nothing has been accepted yet
    on_main = git.documents_on(root, ref)
    if not _uses_asdlc(root, on_main):
        return
    current = git.current_branch(root)
    refused = []
    for line in lines:
        destination = "" if line.deletion else line.remote_ref
        pushed = named_by_git(line.local_ref, line.local_commit, destination, current)
        for one in judged((pushed,)):
            changed, said = git.changed_since(root, ref, one.diff)
            if said is not None:
                refused.append(text.push_unread(one.name, line.local_ref, said))
                continue
            found = guard(one.name, changed, on_main)
            denied = [ruling for ruling in found if ruling.verdict is Verdict.DENY]
            if denied:
                refused.append(text.push_denied(one.name, denied))
    for refusal_text in refused:
        click.echo(refusal_text, err=True)
    if refused:
        raise click.exceptions.Exit(FAILED)


def _grants() -> Path:
    """Give the folder the grants are kept in, under the plugin's own data."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not data:
        raise _fail("CLAUDE_PLUGIN_DATA is not set: this hook is the plugin's", FAILED)
    return Path(data) / "asdlc" / "grants"


def _grant_hook() -> None:
    typed = read_typed_command(sys.stdin)
    if typed is None or typed.command != GRANT_COMMAND:
        return  # nobody typed the command, so there is nothing to record
    if not grants.write(_grants(), typed.session):
        raise _fail("no grant: the session id cannot name a file", FAILED)


def _where(cwd: Path, folders: set[str]) -> dict[str, Checkout]:
    """Give the branch and push destination of each folder whose repo uses asdlc."""
    found = {}
    for folder in folders:
        target = cwd / Path(folder).expanduser()
        # A folder named by a variable, or not made yet, is judged from here.
        root = git.repository(target if files.is_folder(target) else cwd)
        ref = git.base(root) if root else None
        if root and ref and git.documents_on(root, ref):
            found[folder] = Checkout(
                str(root), git.current_branch(root), git.push_destination(root)
            )
    return found


def _merge_hook() -> None:
    call = read_gated_call(sys.stdin)
    if call is None:
        return
    found = parts(call.command) if call.command else ()
    where = _where(call.cwd, {part.folder for part in found} or {""})
    if not where and not call.named:
        return  # no repository here or named uses asdlc, so nothing is refused
    if call.command:
        done = acts(found, where)
    else:
        done = (Act.MERGE,)
    if not done:
        return
    granted = grants.held(_grants(), call.session)
    refused = refusal(done, granted, call.agent)
    if not refused:
        return
    holds: bool | None = True
    if not where and call.named:
        # Only a tool that merges names a repository: ask about that one.
        holds = github.holds_intent(call.cwd, *call.named)
    if holds is False:
        return
    click.echo(hook_text.merge_denial(refused, unknown=holds is None))


def _write_hook() -> None:
    call = read_repository_write(sys.stdin)
    if call is None or not is_main(call.branch):
        return
    granted = grants.held(_grants(), call.session)
    refused = refusal((Act.PUSH,), granted, call.agent)
    if not refused:
        return
    # The repository the call names, not the one the session is in.
    holds = github.holds_intent(call.cwd, call.owner, call.repo)
    if holds is False:
        return
    click.echo(hook_text.merge_denial(refused, unknown=holds is None))


def _revoke_hook() -> None:
    grants.remove(_grants(), read_session(sys.stdin))


_HOOKS = {
    "grant": _grant_hook,
    "guard": _guard_hook,
    "lint": _lint_hook,
    "merge": _merge_hook,
    "pre-push": _pre_push_hook,
    "revoke": _revoke_hook,
    "write": _write_hook,
}


@cli.group(context_settings=_SETTINGS)
def hook() -> None:
    """Something Claude Code runs around a tool call, or git before a push."""


@hook.command("run", context_settings=_SETTINGS)
@click.argument("name")
@universal
def hook_run(options: Options, name: str) -> None:
    """Run one hook. It reads what it is asked about on standard input.

    The target is the hook's name. The hooks are: grant, guard, lint, merge,
    pre-push, revoke, write. `pre-push` reads the refs git names to its hook of that
    name, and the others a Claude Code tool call as JSON.
    """
    if name not in _HOOKS:
        raise _fail(f"no hook '{name}'. The hooks are: {', '.join(_HOOKS)}", NO_TARGET)
    _HOOKS[name]()


@hook.command("new", context_settings=_SETTINGS)
@click.argument("name")
@click.option("--force", is_flag=True, help="Replace a hook asdlc did not write.")
@universal
def hook_new(options: Options, name: str, force: bool) -> None:
    """Install a git hook in this repository. Prints the file it wrote.

    The target is the git hook's name. The git hooks are: pre-push.
    """
    if name not in hook_text.GIT_HOOKS:
        known = ", ".join(hook_text.GIT_HOOKS)
        raise _fail(f"no git hook '{name}'. The git hooks are: {known}", NO_TARGET)
    root = git.repository(options.root)
    if root is None:
        raise _fail(f"{options.root} is not a git repository", NO_REPOSITORY)
    path = git.hooks_folder(root) / name
    existing = files.read_text(path)
    if existing is not None and not hook_text.ours(existing) and not force:
        raise _fail(
            f"{path} exists and asdlc did not write it. Replace it with --force", FAILED
        )
    files.write_program(path, hook_text.git_hook(name))
    click.echo(json.dumps(str(path)) if options.json else str(path))


def _flush_or_discard() -> None:
    """Flush stdout and stderr, and point one that cannot be written at `/dev/null`.

    Python flushes them again as it exits, and a failure there makes the status 120.
    A stream that was closed when Python started is `None`, and is left alone.
    """
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        try:
            stream.flush()
        except OSError:
            with open(os.devnull, "w") as nowhere:
                os.dup2(nowhere.fileno(), stream.fileno())


def main() -> None:
    """Run the command and turn how it ended into an exit status."""
    try:
        try:
            status = cli.main(standalone_mode=False)
        except click.exceptions.Abort:
            sys.exit(INTERRUPTED)
        except click.ClickException as failure:
            failure.show()
            sys.exit(failure.exit_code)
        sys.exit(status if isinstance(status, int) else 0)
    finally:
        # After a signal the status is 130 however the command ended: with stderr
        # gone, click raises `OSError` or `SystemExit` in place of `Abort`.
        if copies.took_a_signal():
            _flush_or_discard()
            sys.exit(INTERRUPTED)
