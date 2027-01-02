"""What git knows: the repository, its branches, and what is on main."""

import contextlib
import os
import signal
import subprocess
import tempfile
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

FETCH_LIMIT = 20.0
FETCH_TRIES = 3
REMOTE_MAIN = "origin/main"


@dataclass(frozen=True)
class Ran:
    """How a program ended: whether it exited 0, and what it printed."""

    ok: bool
    out: str
    err: str


def _git(
    root: Path, *args: str, env: dict[str, str] | None = None, errors: str = "strict"
) -> str | None:
    command = ["git", "-C", str(root), *args]
    done = subprocess.run(
        command, capture_output=True, text=True, errors=errors, env=env
    )
    return done.stdout if done.returncode == 0 else None


def _quoted(name: str) -> str:
    """Give a file's name, in double quotes when git's quoting would hide it.

    A name that is all ASCII and holds a control character, a double quote or a
    backslash is given quoted, so that it does not start with `intent/`, as git
    prints it without `-z`. Every other name is given as it is.
    """
    odd = any(char < " " or char in '\x7f"\\' for char in name)
    return f'"{name}"' if odd and name.isascii() else name


def _names(listed: bytes) -> tuple[str, ...]:
    """Give the file names git printed with `-z`."""
    # A name is the bytes git holds, which need not be UTF-8. Each ends in a NUL,
    # so the last field is empty.
    fields = listed.split(b"\0")[:-1]
    return tuple(_quoted(field.decode(errors="replace")) for field in fields)


def is_shallow(root: Path) -> bool:
    """Say whether the repository holds only part of its history."""
    return _git(root, "rev-parse", "--is-shallow-repository") == "true\n"


def has_remote(root: Path) -> bool:
    """Say whether the repository has a remote named `origin`."""
    return _git(root, "remote", "get-url", "origin") is not None


def fetch(root: Path, limit: float = FETCH_LIMIT) -> bool:
    """Bring what is known of the remote up to date; False when that did not work.

    A fetch that git fails is tried again, `FETCH_TRIES` times in all: one can
    lose the update of a ref to a fetch in another worktree of the clone. The
    tries share `limit` seconds, and it gives up when they are spent.

    It never asks for credentials: git is told not to prompt, and it runs with no
    terminal to ask on. Nothing is read back, so no pipe is left to wait on when
    git is stopped at the limit.
    """
    deadline = time.monotonic() + limit
    for _ in range(FETCH_TRIES):
        try:
            done = subprocess.run(
                ["git", "-C", str(root), "fetch", "--prune", "origin"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
                start_new_session=True,
                timeout=deadline - time.monotonic(),
            )
        except subprocess.TimeoutExpired:
            return False
        if done.returncode == 0:
            return True
    return False


def _ls_remote(
    root: Path, targets: Sequence[str], limit: float | None = None
) -> dict[str, str] | None:
    """Ask the remote for the refs named in full; give each one it has its commit.

    None when it could not be asked, or gave no answer within `limit` seconds.
    Git is told not to prompt for credentials, and runs with no terminal to ask
    on. What it prints goes to a file: a helper it started can outlive it and
    hold a pipe open, and reading that pipe would wait past the limit.
    """
    with tempfile.TemporaryFile() as printed:
        try:
            done = subprocess.run(
                ["git", "-C", str(root), "ls-remote", "origin", *targets],
                stdin=subprocess.DEVNULL,
                stdout=printed,
                stderr=subprocess.DEVNULL,
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
                start_new_session=True,
                timeout=limit,
            )
        except subprocess.TimeoutExpired:
            return None
        if done.returncode != 0:
            return None
        printed.seek(0)
        lines = printed.read().decode(errors="replace").splitlines()
    # A pattern also matches the end of a longer ref, so each name is compared.
    rows = (line.partition("\t") for line in lines)
    return {ref: commit for commit, _, ref in rows if ref in targets}


def remote_heads(
    root: Path, names: Sequence[str], limit: float
) -> frozenset[str] | None:
    """Give those of the branches named that the remote has; None when unanswered.

    With no names the remote is not asked: `ls-remote` with no pattern lists
    every ref.
    """
    if not names:
        return frozenset()
    found = _ls_remote(root, [f"refs/heads/{name}" for name in names], limit)
    if found is None:
        return None
    return frozenset(ref.removeprefix("refs/heads/") for ref in found)


def drop_remote_ref(root: Path, branch: str) -> bool:
    """Remove what the clone holds of a remote's branch; False when git refuses.

    A ref that is not there is no failure.
    """
    return _git(root, "update-ref", "-d", f"refs/remotes/origin/{branch}") is not None


def fetch_branch(root: Path, branch: str, limit: float) -> bool:
    """Bring one branch of the remote into the clone; False when that did not work.

    It is brought to `origin/<branch>` whatever the clone's fetch settings cover,
    and those settings are not changed. When the remote has no such branch, no
    ref of it is left. Asking and fetching share `limit` seconds. It never asks
    for credentials, as `fetch` does not.
    """
    deadline = time.monotonic() + limit
    found = remote_heads(root, (branch,), limit)
    if found is None:
        return False
    if branch not in found:
        return drop_remote_ref(root, branch)
    refspec = f"+refs/heads/{branch}:refs/remotes/origin/{branch}"
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "fetch", "origin", refspec],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            start_new_session=True,
            timeout=deadline - time.monotonic(),
        )
    except subprocess.TimeoutExpired:
        return False
    return done.returncode == 0


def fetch_pull(root: Path, number: int, commit: str, limit: float) -> bool:
    """Bring a commit of a pull request into the clone; False when it is not there.

    GitHub keeps each pull request's newest commit at `refs/pull/<number>/head`,
    one from a fork too. No ref is written for it, so nothing in the clone names
    it. It never asks for credentials, as `fetch` does not.
    """
    with contextlib.suppress(subprocess.TimeoutExpired):
        subprocess.run(
            ["git", "-C", str(root), "fetch", "--no-tags", "--no-write-fetch-head"]
            + ["origin", f"refs/pull/{number}/head"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            start_new_session=True,
            timeout=limit,
        )
    # Looked for whatever the fetch did: a branch of this repository is in already.
    return _git(root, "cat-file", "-e", f"{commit}^{{commit}}") is not None


def fetch_refspecs(root: Path) -> tuple[str, ...]:
    """Give every refspec the clone fetches `origin` by."""
    listed = _git(root, "config", "--get-all", "remote.origin.fetch") or ""
    return tuple(line for line in listed.split("\n") if line)


def document_texts_at(
    root: Path, ref: str, prefix: str = ""
) -> tuple[tuple[tuple[str, str], ...], tuple[tuple[str, str], ...]]:
    """Read every Markdown file under `<prefix>intent/` at a ref.

    Give `(path from the prefix, text)` for each that could be read, and
    `(path from the prefix, reason)` for each that is not UTF-8, the shape
    `files.document_texts` gives. `prefix` is empty for the repository's root,
    and otherwise a folder below it that ends in a slash.

    It starts two git processes however many files there are: one lists them,
    and one prints the text of each.
    """
    folder = f"{prefix}intent"
    done = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "-z", ref, "--", folder],
        capture_output=True,
    )
    listed = done.stdout.decode(errors="replace") if done.returncode == 0 else ""
    # Each entry is `<mode> <type> <object>`, a tab, then the path.
    entries = (entry.partition("\t") for entry in listed.split("\0"))
    found = sorted(
        (path, about.split(" ")[-1])
        for about, _, path in entries
        if path.endswith(".md")
    )
    texts: list[tuple[str, str]] = []
    unreadable: list[tuple[str, str]] = []
    read = _texts(root, [id for _, id in found])
    for (path, _), text in zip(found, read, strict=True):
        if isinstance(text, UnicodeDecodeError):
            unreadable.append((path.removeprefix(prefix), "not-utf-8"))
        elif text is not None:
            texts.append((path.removeprefix(prefix), text))
    return tuple(texts), tuple(unreadable)


def _texts(root: Path, ids: Sequence[str]) -> list[str | UnicodeDecodeError | None]:
    """Give the text of each object named, in order; None for one git has not got.

    For one that is not UTF-8 the failure to decode it is given in its place.

    One git process prints them all. For each it is asked for, `cat-file --batch`
    prints a line `<object> <type> <size>`, then that many bytes, then a newline;
    for one it has not got, the line is `<object> missing` and nothing follows.
    A text is read as Python reads a text file: as UTF-8, with any line ending
    made a newline.
    """
    if not ids:
        return []
    done = subprocess.run(
        ["git", "-C", str(root), "cat-file", "--batch"],
        input="".join(f"{id}\n" for id in ids).encode(),
        capture_output=True,
    )
    printed, at = done.stdout, 0
    texts: list[str | UnicodeDecodeError | None] = []
    for _ in ids:
        end = printed.find(b"\n", at)
        about = printed[at:end].split(b" ") if end >= 0 else []
        if len(about) != 3:
            texts.append(None)
            at = end + 1 if end >= 0 else len(printed)
            continue
        after = end + 1 + int(about[2])
        try:
            raw = printed[end + 1 : after].decode()
        except UnicodeDecodeError as error:
            texts.append(error)
        else:
            texts.append(raw.replace("\r\n", "\n").replace("\r", "\n"))
        at = after + 1
    return texts


def _refs_under(root: Path, folder: str) -> frozenset[str]:
    """List the refs under a folder of refs, each without the folder.

    The whole name is asked for: git's short one for a branch that shares its
    name with a tag is `heads/<name>`.
    """
    listed = _git(root, "for-each-ref", "--format=%(refname)", folder, errors="replace")
    lines = (listed or "").split("\n")
    return frozenset(line.removeprefix(f"{folder}/") for line in lines if line)


def remote_branches(root: Path, remote: str = "origin") -> frozenset[str]:
    """List the branches a remote had when it was last fetched, by its own names."""
    return _refs_under(root, f"refs/remotes/{remote}") - {"HEAD"}


def local_branches(root: Path) -> frozenset[str]:
    """List the local branches."""
    return _refs_under(root, "refs/heads")


def local_tags(root: Path) -> frozenset[str]:
    """List the local tags."""
    return _refs_under(root, "refs/tags")


def remotes(root: Path) -> tuple[str, ...]:
    """List the names of the remotes."""
    listed = _git(root, "remote", errors="replace")
    return tuple(line for line in (listed or "").split("\n") if line)


def settings(root: Path, key: str) -> tuple[str, ...]:
    """Give every value git's configuration holds for a key, in git's order."""
    listed = _git(root, "config", "-z", "--get-all", key, errors="replace")
    return tuple((listed or "").split("\0")[:-1])


def upstreams(root: Path) -> dict[str, str]:
    """Give each branch that has a `branch.<name>.merge` the ref it holds."""
    listed = _git(
        root,
        *("config", "-z", "--get-regexp", r"^branch\..*\.merge$"),
        errors="replace",
    )
    # Each entry is the key, a newline, then the value.
    entries = (e.partition("\n") for e in (listed or "").split("\0")[:-1])
    return {
        key.removeprefix("branch.").removesuffix(".merge"): value
        for key, _, value in entries
    }


def repository(folder: Path) -> Path | None:
    """Give the root of the git repository a folder is in; None when it is in none."""
    top = _git(folder, "rev-parse", "--show-toplevel")
    return Path(top.strip()) if top else None


def git_folder(folder: Path) -> Path | None:
    """Give git's own folder for the repository a folder is in; None when in none.

    A bare repository has one and no work tree, and so does a folder inside `.git`.
    """
    found = _git(folder, "rev-parse", "--absolute-git-dir")
    return Path(found.removesuffix("\n")) if found else None


def _from_the_folder(folder: Path) -> dict[str, str] | None:
    """Give the environment in which git answers for the folder it is run in.

    With `GIT_DIR` set and no work tree named, git takes the folder it runs in as
    the repository's top. `GIT_DIR` is then left out, so git finds the repository
    from the folder. None is the environment as it is.
    """
    if "GIT_WORK_TREE" in os.environ or setting(folder, "core.worktree"):
        return None
    return {name: value for name, value in os.environ.items() if name != "GIT_DIR"}


def top(folder: Path) -> Path | None:
    """Give the top of the work tree a folder is in, whatever `GIT_DIR` says.

    None when it is in none, as a folder inside git's own folder is.
    """
    env = _from_the_folder(folder)
    found = _git(folder, "rev-parse", "--show-toplevel", env=env)
    return Path(found.strip()) if found else None


def inside_git_folder(folder: Path) -> bool:
    """Say whether a folder is inside git's own folder, whatever `GIT_DIR` says."""
    env = _from_the_folder(folder)
    answer = _git(folder, "rev-parse", "--is-inside-git-dir", env=env)
    return (answer or "").strip() == "true"


def base(root: Path) -> str | None:
    """Give the ref that stands for main: the remote's when there is one.

    Return None when the repository has no main at all.
    """
    for ref in ("origin/main", "main"):
        if _git(root, "rev-parse", "--verify", "--quiet", ref) is not None:
            return ref
    return None


def current_branch(root: Path) -> str:
    return (_git(root, "branch", "--show-current") or "").strip()


def documents_on(root: Path, ref: str) -> frozenset[str]:
    """List the files under `intent/` at a ref."""
    done = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--name-only", "-z"]
        + [ref, "--", "intent"],
        capture_output=True,
    )
    return frozenset(_names(done.stdout)) if done.returncode == 0 else frozenset()


def paths_on(root: Path, ref: str) -> frozenset[str]:
    """List every file at a ref, by its path from the repository's root."""
    done = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--full-tree", "--name-only", "-z"]
        + [ref],
        capture_output=True,
    )
    return frozenset(_names(done.stdout)) if done.returncode == 0 else frozenset()


def skills_on(root: Path, ref: str, prefix: str = "") -> frozenset[str]:
    """Name the skills at a ref, as `files.skill_names` names those of a folder.

    `prefix` is as `document_texts_at` takes it.
    """
    folder = f"{prefix}.claude/skills/"
    found = (
        path.removeprefix(folder).split("/")
        for path in paths_on(root, ref)
        if path.startswith(folder)
    )
    return frozenset(parts[0] for parts in found if parts[1:] == ["SKILL.md"])


def paths_held(root: Path) -> frozenset[str] | None:
    """List the paths under `intent/` and `.asdlc/` that commits have held.

    The commits are those reached from `HEAD`, a branch, a remote's branch or a
    tag, so a path deleted since is listed, and one that only a stash or a note
    holds is not. Give None when git fails.
    """
    # --ignore-missing covers only what is named after it, so it goes before HEAD.
    done = subprocess.run(
        ["git", "-C", str(root), "log", "--ignore-missing"]
        + ["HEAD", "--branches", "--remotes", "--tags"]
        + ["--full-history", "--diff-merges=separate", "--root"]
        + ["--no-renames", "--no-show-signature", "-z", "--name-only", "--format="]
        + ["--", "intent", ".asdlc"],
        capture_output=True,
    )
    if done.returncode != 0:
        return None
    # A name is the bytes git holds, which need not be UTF-8.
    names = done.stdout.decode(errors="replace").split("\0")
    return frozenset(name.lstrip("\n") for name in names) - {""}


def _switching(root: Path, *args: str) -> Ran:
    """Run `git switch`, and give whether it exited 0 and what it said on stderr.

    The message can name a file in bytes that are not UTF-8, so they are
    replaced. Git exits 0 when it could not create a file, so the caller reads
    the message, and `LC_ALL=C` keeps its words from being translated. Git
    words that failure otherwise when it writes files in parallel, so
    `checkout.workers` is 1 whatever the configuration holds.
    """
    command = ["git", "-C", str(root), "-c", "checkout.workers=1"]
    command += ["switch", "--quiet", *args]
    env = {**os.environ, "LC_ALL": "C"}
    done = subprocess.run(command, capture_output=True, env=env)
    return Ran(done.returncode == 0, "", done.stderr.decode(errors="replace"))


def create_branch_strictly(root: Path, name: str, ref: str) -> bool:
    """Make a branch at `ref` and switch to it; False when git refuses.

    This is `asdlc branch new`'s. A message from git that is not UTF-8 raises
    `UnicodeDecodeError`, even when git exits 0, so a command that does not read
    the message cannot report success over a file git could not create.
    """
    return _git(root, "switch", "--quiet", "--create", name, ref) is not None


def create_branch(root: Path, name: str, ref: str) -> Ran:
    """Make a branch at `ref` and switch to it; not ok when git refuses."""
    return _switching(root, "--create", name, ref)


def switch(root: Path, name: str) -> Ran:
    """Switch to a branch that exists; not ok when git refuses."""
    return _switching(root, name)


def ahead(root: Path, ref: str) -> int:
    """Count the commits the current branch has that `ref` does not."""
    counted = _git(root, "rev-list", "--count", f"{ref}..HEAD")
    return int(counted) if counted else 0


def commit_empty(root: Path, subject: str) -> bool:
    """Add a commit that changes no file, whatever is staged; False when git refuses.

    The commit carries its parent's tree, so the index and the working tree are
    left as they were. Git refuses when it cannot tell who is committing.
    """
    made = _git(root, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", subject)
    if made is None:
        return False
    return _git(root, "reset", "--quiet", "--soft", made.strip()) is not None


def hooks_folder(root: Path) -> Path:
    """Give the folder git runs this repository's hooks from."""
    listed = _git(root, "rev-parse", "--git-path", "hooks") or ".git/hooks"
    folder = Path(listed.strip())
    return folder if folder.is_absolute() else root / folder


def branches(root: Path) -> frozenset[str]:
    """List the branches that exist here or on the remote, without a remote prefix."""
    listed = _git(
        root, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes"
    )
    names = (line.strip() for line in (listed or "").split("\n"))
    return frozenset(name.removeprefix("origin/") for name in names if name)


def branches_within(root: Path, ref: str) -> frozenset[str]:
    """List the branches whose every ref holds no commit that `ref` lacks.

    A branch's refs are its local one and the remote's, and the names are those
    `branches` gives. Empty when git gives no answer.
    """
    listed = _git(
        root,
        *("for-each-ref", "--format=%(refname:short)", "--no-merged", ref),
        *("refs/heads", "refs/remotes"),
    )
    if listed is None:
        return frozenset()
    names = (line.strip() for line in listed.split("\n"))
    ahead = frozenset(name.removeprefix("origin/") for name in names if name)
    return branches(root) - ahead


def user_name(root: Path) -> str:
    return (_git(root, "config", "user.name") or "").strip()


def setting(root: Path, key: str) -> str:
    """Give what git's configuration holds for a key; empty when it is not set."""
    return (_git(root, "config", "--get", key) or "").strip()


def has_branch(root: Path, branch: str) -> bool:
    return _git(root, "rev-parse", "--verify", "--quiet", branch) is not None


def changed_since(
    root: Path, ref: str, branch: str = "HEAD"
) -> tuple[tuple[str, ...], str | None]:
    """List the files a branch changed since it left `ref`, or say why it cannot.

    The second value is None when `git diff` exited 0. When it exited non-zero it
    is what git printed on stderr, which can be empty, and there are no files. An
    empty answer is a branch that changes nothing when the second value is None.
    """
    done = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", "--no-renames", "-z"]
        + [f"{ref}...{branch}"],
        capture_output=True,
    )
    if done.returncode != 0:
        return (), done.stderr.decode(errors="replace").strip()
    return _names(done.stdout), None


def file_change(root: Path, ref: str, commit: str, path: str) -> str:
    """Give what a commit changed in a file since it left `ref`, as a diff's hunks.

    The lines git prints above the first `@@` are left out, and a byte that is not
    UTF-8 is replaced. Empty when the file is as it was, or was not there then.
    """
    done = subprocess.run(
        ["git", "-C", str(root), "diff", "--no-renames", "--no-color", "--no-ext-diff"]
        + ["--no-textconv", "--diff-filter=M", "--unified=3", f"{ref}...{commit}", "--"]
        + [f":(top,literal){path}"],
        capture_output=True,
    )
    if done.returncode != 0:
        return ""
    printed = done.stdout.decode(errors="replace")
    _, found, hunks = printed.partition("\n@@ ")
    return f"@@ {hunks}" if found else ""


def file_at(root: Path, ref: str, path: str) -> str | None:
    """Give a file's text at a ref; None when the ref has no such file."""
    return _git(root, "show", f"{ref}:{path}")


def utf8_at(root: Path, ref: str, path: str) -> tuple[str | None, bool]:
    """Give a file's text at a ref, and whether the file is there and is not UTF-8.

    The pair is the one `files.read_utf8` gives: with no file it is `(None, False)`,
    and for one that is not UTF-8 `(None, True)`.
    """
    try:
        return file_at(root, ref, path), False
    except UnicodeDecodeError:
        return None, True


def uncommitted(root: Path) -> tuple[tuple[str, ...], str | None]:
    """List the paths with a change that is not committed, or say why it cannot.

    The second value is None when git answered. When git exited non-zero it is
    what git printed on stderr, which can be empty, and there are no paths.

    Untracked files are among them, and files git ignores are not. The user's
    `status.showUntrackedFiles` does not change the answer. An empty answer is a
    clean checkout when the second value is None.
    """
    done = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-z"]
        + ["--untracked-files=normal"],
        capture_output=True,
    )
    if done.returncode != 0:
        return (), done.stderr.decode(errors="replace").strip()
    entries = done.stdout.decode(errors="replace").split("\0")
    paths: list[str] = []
    renamed_from = False
    for entry in entries:
        if not renamed_from and len(entry) > 3:
            paths.append(entry[3:])
        # After a rename or a copy, the next entry is the path it came from.
        renamed_from = not renamed_from and bool(set(entry[:2]) & set("RC"))
    return tuple(paths), None


def position(root: Path) -> str:
    """Give where the checkout is: its branch, or its commit when it is on none."""
    return current_branch(root) or (_git(root, "rev-parse", "HEAD") or "").strip()


def switch_back(root: Path, position: str) -> bool:
    """Put the checkout back where `position` found it; False when git refuses."""
    if has_branch(root, f"refs/heads/{position}"):
        return switch(root, position).ok
    return _switching(root, "--detach", position).ok


def checked_out(root: Path) -> dict[str, Path]:
    """Give each branch a worktree of the clone has checked out, and that worktree."""
    listed = _git(root, "worktree", "list", "--porcelain") or ""
    held = {}
    for block in listed.split("\n\n"):
        fields = dict(line.partition(" ")[::2] for line in block.splitlines())
        branch = fields.get("branch", "")
        if "worktree" in fields and branch.startswith("refs/heads/"):
            held[branch.removeprefix("refs/heads/")] = Path(fields["worktree"])
    return held


def held_elsewhere(root: Path) -> dict[str, str]:
    """Give each branch another worktree of the clone holds, and that worktree.

    `root` is the top of one worktree, which is the one left out.
    """
    here = root.resolve()
    return {
        branch: str(folder)
        for branch, folder in checked_out(root).items()
        if folder.resolve() != here
    }


def switch_new(root: Path, branch: str, ref: str) -> Ran:
    """Make a branch at `ref` with no upstream and switch to it; not ok when refused.

    `create_branch` gives its branch the ref as an upstream. A task's branch is
    pushed under its own name, so it must not take `origin/main` as one.
    """
    return _switching(root, "--no-track", "--create", branch, ref)


def switch_from_remote(root: Path, branch: str) -> Ran:
    """Put a local branch at the remote's commit for it, and switch to it.

    It makes the branch when there is none and moves one that is there, as
    `git switch -C <branch> origin/<branch>` does. Not ok when git refuses.

    That command also records the remote's branch as the upstream, and where
    git cannot write its configuration, as in a sandboxed session, it stops
    part way: the branch is made, the checkout is still on the old one, and the
    new one's files are left staged there. So the switch is made with
    `--no-track`, and the upstream is recorded afterwards where it can be. It
    is for a person's own `git push` later, and nothing here reads it.
    """
    remote = f"origin/{branch}"
    made = _switching(root, "--no-track", "--force-create", branch, remote)
    if made.ok:
        _git(root, "branch", "--quiet", f"--set-upstream-to={remote}", branch)
    return made


def switch_at(root: Path, branch: str, ref: str) -> Ran:
    """Put a local branch at `ref` with no upstream and switch to it.

    The branch may be the one that is checked out. Not ok when git refuses the
    switch, which leaves the branch where it was. An upstream the branch had is
    removed after the switch, where git can write its configuration: see
    `switch_from_remote`.
    """
    made = _switching(root, "--no-track", "--force-create", branch, ref)
    if made.ok:
        _git(root, "branch", "--quiet", "--unset-upstream", branch)
    return made


def move_branch(root: Path, branch: str, commit: str) -> bool:
    """Move a local branch that is not checked out to a commit.

    False when git refuses, as it does for a branch a worktree has checked out.
    """
    return _git(root, "branch", "--quiet", "--force", branch, commit) is not None


def move_checkout(root: Path, commit: str) -> bool:
    """Move the checked-out branch to a commit, keeping what is not committed.

    False when git refuses, as it does rather than write over a change.
    """
    return _git(root, "reset", "--quiet", "--keep", commit) is not None


def lacks(root: Path, branch: str, ref: str) -> bool:
    """Say whether `ref` has a commit that `branch` has not.

    False when either of them is not there.
    """
    counted = _git(root, "rev-list", "--count", f"{branch}..{ref}")
    return int(counted or 0) > 0


def delete_branch(root: Path, branch: str) -> bool:
    """Delete a local branch, merged or not; False when git refuses."""
    return _git(root, "branch", "--quiet", "-D", branch) is not None


@contextlib.contextmanager
def _terminable() -> Iterator[None]:
    """Raise `KeyboardInterrupt` for SIGTERM and SIGHUP, unless they are ignored."""
    before = {
        number: handler
        for number in (signal.SIGTERM, signal.SIGHUP)
        if (handler := signal.getsignal(number)) != signal.SIG_IGN
    }
    try:
        for number in before:
            signal.signal(number, signal.default_int_handler)
        yield
    finally:
        for number, handler in before.items():
            signal.signal(number, handler)


def _pushing(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run `git push` where nothing can ask: no terminal, stdin or git prompt.

    It has no time limit, since a `pre-push` hook may run for long. In a session
    of its own it is not sent the signals of the terminal or of this process's
    group, so a SIGINT, SIGTERM or SIGHUP taken here is passed on as an
    interrupt to it and to what it started.
    """
    command = ["git", "-C", str(root), "push", *args]
    with (
        _terminable(),
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            start_new_session=True,
        ) as started,
    ):
        try:
            out, err = started.communicate()
        except BaseException:
            _interrupt(started)
            raise
    return subprocess.CompletedProcess(command, started.returncode, out, err)


def _interrupt(started: subprocess.Popen[str]) -> None:
    """Interrupt a program's process group, and kill what is still there."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(started.pid, signal.SIGINT)
        try:
            started.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(started.pid, signal.SIGKILL)


def push_claim(root: Path, branch: str, expected: str = "") -> Ran:
    """Push a branch, only if the remote still has it at `expected`.

    An empty `expected` is only if the remote has no branch of that name. The
    lease is what says "only if". `out` is what `git push --porcelain`
    printed, for `claimed` in `domain/build.py` to read: a push can exit 0 and
    have claimed nothing. Git is told not to ask for credentials.
    """
    lease = f"--force-with-lease={branch}:{expected}"
    done = _pushing(root, "--porcelain", "-u", lease, "origin", branch)
    return Ran(done.returncode == 0, done.stdout, done.stderr)


def remote_branch(root: Path, branch: str) -> str | None:
    """Ask the remote itself for the commit it has a branch at.

    Give the commit, `""` when the remote has no such branch, or None when it
    could not be asked. What the last fetch brought is not read. Git is told not
    to ask for credentials.
    """
    target = f"refs/heads/{branch}"
    found = _ls_remote(root, (target,))
    return None if found is None else found.get(target, "")


def push(root: Path, branch: str, commit: str, expected: str) -> Ran:
    """Push one commit to a branch, while the remote still has it at `expected`.

    `out` is what `git push --porcelain` printed. The destination is named in
    full, so no configuration can send the commit to another branch. The lease
    refuses a branch that has moved or been deleted since it was read. Git is
    told not to ask for credentials.
    """
    target = f"refs/heads/{branch}"
    lease = f"--force-with-lease={target}:{expected}"
    refspec = f"{commit}:{target}"
    done = _pushing(root, "--porcelain", lease, "origin", refspec)
    return Ran(done.returncode == 0, done.stdout, done.stderr.strip())


def messages(root: Path, span: str, path: str) -> tuple[str, ...]:
    """Give the message of each commit in a range that changed a path, oldest first.

    Merge commits are left out.
    """
    listed = _git(
        root,
        *("log", "--reverse", "--no-merges", "--format=%B%x00", span, "--", path),
        errors="replace",
    )
    return tuple(part.strip() for part in (listed or "").split("\0") if part.strip())


def main_checkout(root: Path) -> Path:
    """Give the root of the main checkout, which `root` is or is a worktree of."""
    common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common.strip()).parent if common else root


def push_destination(root: Path) -> str:
    """Give the branch a push with no refspec would update; empty when unknown."""
    ref = _git(root, "rev-parse", "--abbrev-ref", "@{push}")
    return ref.strip().partition("/")[2] if ref else ""


def commit_at(root: Path, ref: str) -> str:
    """Give the commit a ref names; empty when there is no such ref."""
    return (_git(root, "rev-parse", "--verify", "--quiet", ref) or "").strip()


def head(root: Path) -> str:
    """Give the commit the checkout is on."""
    return (_git(root, "rev-parse", "HEAD") or "").strip()


def delete_remote(root: Path, branch: str, commit: str) -> bool:
    """Delete a branch from the remote, only while the remote has it at `commit`.

    The lease is what says "only while": a branch that has moved is someone
    else's by now, and is left. False when nothing was deleted.
    """
    lease = f"--force-with-lease={branch}:{commit}"
    done = _pushing(root, "--quiet", lease, "origin", f":{branch}")
    return done.returncode == 0


def holds_merge(root: Path, span: str) -> bool:
    """Say whether a range has a merge commit.

    False when git gives no answer.
    """
    counted = _git(root, "rev-list", "--count", "--merges", span)
    return int(counted or 0) > 0


def commits(root: Path, span: str) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    """Give the commits of a range, oldest first, without merge commits.

    Each is `(id, subject, the files it changed)`. A commit always comes after
    the commits it was made on top of. Between two lines of history that a
    merge joined, the order is git's.
    """
    done = subprocess.run(
        [
            *("git", "-C", str(root), "log", "--reverse", "--topo-order"),
            *("--no-merges", "--no-renames", "--name-only", "-z"),
            "--no-show-signature",
            *("--format=%x00%H%x1f%s", span),
        ],
        capture_output=True,
    )
    if done.returncode != 0:
        return ()
    # Every field ends in a NUL. An empty one comes before each commit's id and
    # subject, and a name is never empty, so no name can start a commit.
    found: list[tuple[str, str, list[str]]] = []
    starts = False
    for field in done.stdout.split(b"\0"):
        text = field.decode(errors="replace")
        if not text:
            starts = True
        elif starts:
            id, _, subject = text.partition("\x1f")
            found.append((id, subject, []))
            starts = False
        else:
            names = found[-1][2]
            # git puts one newline in front of a commit's first name.
            names.append(_quoted(text if names else text.removeprefix("\n")))
    return tuple((id, subject, tuple(names)) for id, subject, names in found)


def history(root: Path, ref: str) -> tuple[tuple[str, int, str, tuple[str, ...]], ...]:
    """Give every commit a ref holds that is not a merge, oldest first.

    Each is `(id, when it was written in seconds, subject, the files it added or
    changed)`. A file a commit removed is not listed. A commit always comes after
    the commits it was made on top of.
    """
    listed = _git(
        root,
        *("-c", "core.quotePath=false", "log", "--reverse", "--topo-order"),
        *("--no-merges", "--no-renames", "--name-status"),
        *("--format=%x1e%H%x1f%at%x1f%s", ref),
        errors="replace",
    )
    found = []
    for record in (listed or "").split("\x1e")[1:]:
        head, _, rest = record.partition("\n")
        id, when, subject = head.split("\x1f", 2)
        # Each line is a status letter, a tab, then the path.
        changed = (line.partition("\t") for line in rest.split("\n") if line)
        files = tuple(path for status, _, path in changed if status != "D")
        found.append((id, int(when), subject, files))
    return tuple(found)


def commit_ids(root: Path, ref: str) -> frozenset[str]:
    """Give the id of every commit a ref holds, merges included."""
    return frozenset((_git(root, "rev-list", ref) or "").split())


def merged_files(root: Path, ref: str) -> dict[str, tuple[str, ...]]:
    """Give, for each merge on a ref's own line, the files it brought in or removed."""
    listed = _git(
        root,
        *("-c", "core.quotePath=false", "log", "--first-parent", "--merges"),
        *("--diff-merges=first-parent", "--no-renames", "--name-only"),
        "--no-show-signature",
        *("--format=%x1e%H", ref),
        errors="replace",
    )
    found = {}
    for record in (listed or "").split("\x1e")[1:]:
        id, _, rest = record.partition("\n")
        found[id] = tuple(line for line in rest.split("\n") if line)
    return found


def merges(root: Path, ref: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Give each merge on a ref's own line as its subject and its files.

    The files are the ones the merge brought in or removed. Newest merge first.
    """
    listed = _git(
        root,
        *("-c", "core.quotePath=false", "log", "--first-parent", "--merges"),
        *("--diff-merges=first-parent", "--no-renames", "--name-only"),
        "--no-show-signature",
        *("--format=%x1e%s", ref),
        # A name is the bytes git holds, which need not be UTF-8.
        errors="replace",
    )
    found = []
    for record in (listed or "").split("\x1e")[1:]:
        subject, _, rest = record.partition("\n")
        found.append((subject, tuple(line for line in rest.split("\n") if line)))
    return tuple(found)


def left_at(root: Path, merge: str) -> str | None:
    """Give the commit a merged branch left its base at; None when not to be had.

    That is what the branch's first commit was made on, whatever was merged into
    the branch later.
    """
    listed = _git(
        root,
        *("rev-list", "--reverse", "--topo-order", "--no-merges", "--parents"),
        f"{merge}^1..{merge}^2",
    )
    first = (listed or "").split("\n")[0].split()
    return first[1] if len(first) > 1 else None


def merge_bases(root: Path, merge: str) -> tuple[str, ...]:
    """Give every best common commit of a merge's two parents."""
    listed = _git(root, "merge-base", "--all", f"{merge}^1", f"{merge}^2")
    return tuple((listed or "").split())


def merged_parents(root: Path, merge: str) -> tuple[str, ...]:
    """Give every parent of every merge commit a merged branch brought."""
    listed = _git(root, "rev-list", "--merges", "--parents", f"{merge}^1..{merge}^2")
    rows = (line.split() for line in (listed or "").split("\n") if line)
    return tuple(parent for row in rows for parent in row[1:])


def first_parents_since(root: Path, merge: str, left: str) -> tuple[str, ...]:
    """Give the commits on a merge's first-parent line that `left` does not reach."""
    listed = _git(root, "rev-list", "--first-parent", f"{merge}^1", f"^{left}")
    return tuple((listed or "").split())


def changes_between(root: Path, before: str, after: str) -> tuple[tuple[str, str], ...]:
    """Give what differs from one commit to another, each `(status letter, path)`.

    A path is given as git holds it, and one that is not UTF-8 is left out.
    """
    # Read as bytes, not through `_git`, which translates line endings. With -z
    # git neither quotes nor escapes a path.
    command = ["git", "-C", str(root), "diff", "--no-renames", "--name-status", "-z"]
    done = subprocess.run([*command, before, after], capture_output=True)
    if done.returncode != 0:
        return ()
    fields = done.stdout.split(b"\0")[:-1]
    changes: list[tuple[str, str]] = []
    for status, path in zip(fields[::2], fields[1::2], strict=True):
        try:
            changes.append((status.decode(), path.decode()))
        except UnicodeDecodeError:
            continue
    return tuple(changes)


def merge(root: Path, ref: str) -> Ran:
    """Merge a ref into the checkout's branch; not ok when it did not merge cleanly.

    A merge that conflicts is left as git left it. What git says on stderr is
    given as a switch gives it: the bytes that are not UTF-8 replaced, and in
    git's own words, since `LC_ALL=C` and `checkout.workers` are set as there.
    What it prints on stdout is never decoded.
    """
    command = ["git", "-C", str(root), "-c", "checkout.workers=1"]
    command += ["merge", "--quiet", "--no-edit", ref]
    env = {**os.environ, "LC_ALL": "C"}
    done = subprocess.run(command, capture_output=True, env=env)
    return Ran(done.returncode == 0, "", done.stderr.decode(errors="replace"))


def conflicts(root: Path) -> tuple[str, ...]:
    """List the files a merge left in conflict."""
    command = ["git", "-C", str(root), "diff", "--name-only", "--diff-filter=U"]
    done = subprocess.run(command, capture_output=True)
    listed = done.stdout.decode(errors="replace") if done.returncode == 0 else ""
    return tuple(line for line in listed.split("\n") if line)


def merging(root: Path) -> bool:
    """Say whether a merge is in progress in the checkout."""
    return _git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD") is not None
