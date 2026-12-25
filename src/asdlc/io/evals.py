"""The copies an eval runs in, and the programs run in them."""

import functools
import hashlib
import os
import shutil
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from asdlc.io import git

_TODAYS = ("CLAUDE.md", ".claude")
_WAIT = 0.2
_CHUNK = 1 << 20


@functools.cache
def _repository_variables() -> frozenset[str]:
    """Ask git for the variables that tie it to one repository."""
    asked = ["git", "rev-parse", "--local-env-vars"]
    done = subprocess.run(asked, capture_output=True, text=True, check=True)
    return frozenset(done.stdout.split())


def _environment() -> dict[str, str]:
    """Give the environment git is run with, so that `-C` decides the repository."""
    left_out = _repository_variables()
    return {name: value for name, value in os.environ.items() if name not in left_out}


def _git(folder: Path, *args: str, stdin: str | None = None) -> str | None:
    done = subprocess.run(
        ["git", "-C", str(folder), *args],
        capture_output=True,
        text=True,
        input=stdin,
        env=_environment(),
    )
    return done.stdout if done.returncode == 0 else None


def program(root: Path) -> str:
    """Give the program that is run as `claude`: the git config key `asdlc.claude`."""
    return git.setting(root, "asdlc.claude") or shutil.which("claude") or "claude"


def installed_record() -> str | None:
    """Give Claude Code's record of installed plugins; None when there is none."""
    path = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    return path.read_text() if path.is_file() else None


def copy_folder(source: Path, target: Path) -> None:
    """Copy a copy, links as links."""
    shutil.copytree(source, target, symlinks=True, dirs_exist_ok=True)


def write_lines(path: Path, lines: Sequence[str]) -> None:
    path.write_text("".join(f"{line}\n" for line in lines))


def append_line(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as out:
        out.write(f"{line}\n")


def ignores(root: Path, path: str) -> bool:
    """Say whether git ignores a path in a repository."""
    return _git(root, "check-ignore", "-q", path) is not None


def new_folder() -> Path:
    """Make an empty folder directly under `/tmp`.

    A project's `CLAUDE.md` is not loaded from inside a session's scratch folder,
    which `TMPDIR` may point at.
    """
    top = "/tmp" if os.path.isdir("/tmp") else None
    return Path(tempfile.mkdtemp(prefix="asdlc-eval-", dir=top)).resolve()


def remove_folder(folder: Path) -> None:
    shutil.rmtree(folder, ignore_errors=True)


def _remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def make_copy(source: Path, start: str, folder: Path) -> bool:
    """Make `folder` a repository holding `start` of `source` and nothing later.

    It has no remote and no tag. The tracked `CLAUDE.md` and `.claude/` of the
    source's checkout replace its own, `.asdlc/evals/` is removed, and that is
    committed. Nothing left in it names the source. False when `start` could not
    be had.
    """
    steps = (
        ("init", "-q", "-b", "main"),
        ("fetch", "-q", "--no-tags", str(source), start),
        ("checkout", "-q", "-B", "main", "FETCH_HEAD"),
    )
    if any(_git(folder, *step) is None for step in steps):
        return False
    for name in (*_TODAYS, ".asdlc/evals"):
        _remove(folder / name)
    listed = _git(source, "ls-files", "-z", "--", *_TODAYS) or ""
    copied = [path for path in listed.split("\0") if (source / path).is_file()]
    for path in copied:
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source / path, folder / path)
    _git(folder, "add", "-A")
    if copied:
        _git(folder, "add", "-f", "--", *copied)
    committed = _git(
        folder,
        *("-c", "user.name=asdlc", "-c", "user.email=eval@localhost"),
        *("-c", "commit.gpgsign=false", "commit", "-q", "--no-verify"),
        *("--allow-empty", "-m", "The configuration under test"),
    )
    for name in ("FETCH_HEAD", "ORIG_HEAD", "logs"):
        _remove(folder / ".git" / name)
    return committed is not None


def manifest(folder: Path) -> dict[str, str]:
    """Give every file and link in a folder, outside `.git`, with what it holds."""
    found = {}
    for top, folders, names in os.walk(folder):
        if Path(top) == folder and ".git" in folders:
            folders.remove(".git")
        links = [name for name in folders if (Path(top) / name).is_symlink()]
        for name in (*names, *links):
            path = Path(top) / name
            if path.is_symlink():
                held = f"link {os.readlink(path)}"
            elif path.is_file():
                mode = path.stat().st_mode & 0o111
                held = f"{hashlib.sha256(path.read_bytes()).hexdigest()} {mode}"
            else:
                held = "special"
            found[path.relative_to(folder).as_posix()] = held
    return found


def ignored(clean: Path, paths: Sequence[str]) -> frozenset[str]:
    """Give the paths that a clean copy's ignore rules cover."""
    if not paths:
        return frozenset()
    asked = "".join(f"{path}\0" for path in paths)
    listed = _git(clean, "check-ignore", "-z", "--stdin", stdin=asked) or ""
    return frozenset(path for path in listed.split("\0") if path)


def remove_files(folder: Path, paths: Sequence[str]) -> None:
    """Remove files and links, then every folder left with nothing in it.

    A tool can take an emptied folder for a broken one: `uv` refuses to run
    beside a `.venv/` that has no Python in it.
    """
    for path in paths:
        _remove(folder / path)
    for top, _, _ in os.walk(folder, topdown=False):
        inside = Path(top).relative_to(folder).parts
        if inside and inside[0] != ".git" and not os.listdir(top):
            os.rmdir(top)


def restore_git(folder: Path, clean: Path) -> None:
    """Put a clean copy's `.git` in place of whatever a run left in its own."""
    _remove(folder / ".git")
    shutil.copytree(clean / ".git", folder / ".git", symlinks=True)


def file_bytes(root: Path, commit: str, path: str) -> bytes | None:
    """Give a file as it is at a commit; None when it is not there."""
    done = subprocess.run(
        ["git", "-C", str(root), "cat-file", "blob", f"{commit}:{path}"],
        capture_output=True,
        env=_environment(),
    )
    return done.stdout if done.returncode == 0 else None


def write_files(folder: Path, held: Mapping[str, bytes]) -> bool:
    """Write files into a copy; False, writing nothing, when one would leave it.

    A link a run made could send a write anywhere the person can write.
    """
    top = folder.resolve()
    for path in held:
        target = folder / path
        if target.is_symlink() or not target.resolve().is_relative_to(top):
            return False
    for path, content in held.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(content)
    return True


def _end(started: subprocess.Popen) -> None:
    """Kill a program and everything left in its process group."""
    try:
        os.killpg(started.pid, signal.SIGKILL)
    except ProcessLookupError, PermissionError:
        pass
    started.wait()


def run(
    argv: Sequence[str],
    folder: Path,
    env: Mapping[str, str],
    limit: float,
    refused: Callable[[str], str | None] = lambda line: None,
) -> tuple[int | None, tuple[str, ...], str]:
    """Run a program in a folder, and kill what it leaves running.

    Give its exit status, the lines it printed, stdout and stderr together, and
    why it was stopped: empty when it ended by itself. It is stopped after
    `limit` seconds, and as soon as `refused` gives a reason for a line. Output
    goes to a file, so a child left holding it cannot keep this waiting.
    """
    with tempfile.TemporaryFile() as out:
        try:
            started = subprocess.Popen(
                argv,
                cwd=folder,
                env={**env, "PWD": str(folder)},
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError as problem:
            return None, (), f"it could not be run: {problem}"
        until, read, pending, why = time.monotonic() + limit, 0, b"", ""
        lines: list[str] = []
        try:
            while not why:
                done = started.poll() is not None
                # Read at a position: the program writes to this file at its own,
                # which a seek here would move under it.
                while more := os.pread(out.fileno(), _CHUNK, read):
                    pending += more
                    read += len(more)
                *whole, pending = pending.split(b"\n")
                if done and pending:
                    whole, pending = [*whole, pending], b""
                for line in (raw.decode(errors="replace") for raw in whole):
                    lines.append(line)
                    why = why or refused(line) or ""
                if done:
                    break
                if time.monotonic() > until:
                    why = why or f"it ran for more than {limit:g} seconds"
                time.sleep(_WAIT)
        finally:
            _end(started)
        return started.returncode, tuple(lines), why
