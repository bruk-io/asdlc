"""The copies an eval runs in, and the programs run in them."""

import contextlib
import functools
import hashlib
import os
import shutil
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Literal, overload

from asdlc.io import git

_TODAYS = ("CLAUDE.md", ".claude")
_WAIT = 0.2
_CHUNK = 1 << 20
_LOOKUP_SECONDS = 60
_LISTING_SECONDS = 10
_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


class _Signals:
    """What has happened to the signals that `interruptible` takes."""

    taken = False
    holds = 0
    due = False


def _take(number: int, frame: object) -> None:
    """Raise `KeyboardInterrupt` for the first signal, and ignore the later ones.

    Raises:
        KeyboardInterrupt: for the first signal, when nothing holds it.
    """
    if _Signals.taken:
        return
    _Signals.taken = True
    if _Signals.holds:
        _Signals.due = True
    else:
        raise KeyboardInterrupt


def _put_back(before: Mapping[signal.Signals, Any]) -> None:
    for number, handler in before.items():
        signal.signal(number, handler)


@contextlib.contextmanager
def interruptible() -> Iterator[None]:
    """Turn the first SIGINT, SIGTERM or SIGHUP into a `KeyboardInterrupt`.

    Later ones are ignored, so that they cannot stop the clean-up. A signal that
    was ignored on entry stays ignored, so a run under `nohup` outlives its
    terminal. `took_a_signal` says afterwards whether one arrived.

    Raises:
        KeyboardInterrupt: for one that arrives while the handlers are put back.
    """
    _Signals.taken = _Signals.due = False
    before = {
        number: handler
        for number in _SIGNALS
        if (handler := signal.getsignal(number)) != signal.SIG_IGN
    }
    try:
        for number in before:
            signal.signal(number, _take)
        yield
    finally:
        try:
            _put_back(before)
        except KeyboardInterrupt:
            _put_back(before)
            raise


def took_a_signal() -> bool:
    """Say whether the latest `interruptible` block took a signal."""
    return _Signals.taken


@contextlib.contextmanager
def held() -> Iterator[None]:
    """Hold a signal for the length of a block, and act on it at the end.

    Outside `interruptible` it does nothing.

    Raises:
        KeyboardInterrupt: when a signal arrived while it was held.
    """
    _Signals.holds += 1
    try:
        yield
    finally:
        _Signals.holds -= 1
        if _Signals.due and not _Signals.holds:
            _Signals.due = False
            raise KeyboardInterrupt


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


@overload
def _ran_git(
    folder: Path, args: Sequence[str], stdin: str | None, text: Literal[True]
) -> str | None: ...


@overload
def _ran_git(folder: Path, args: Sequence[str]) -> bytes | None: ...


def _ran_git(
    folder: Path, args: Sequence[str], stdin: str | None = None, text: bool = False
) -> str | bytes | None:
    """Run git, and give what it printed; None when it failed.

    It is started as `run` starts a program, so that an interrupt kills what git
    started as well as git.

    Raises:
        KeyboardInterrupt: when interrupted, after git and its group are killed.
    """
    env, started = _environment(), None
    try:
        try:
            with held():
                started = subprocess.Popen(
                    ["git", "-C", str(folder), *args],
                    stdin=None if stdin is None else subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=text,
                    env=env,
                    start_new_session=True,
                )
            printed, _ = started.communicate(stdin)
        finally:
            if started is not None:
                _end(started)
    except KeyboardInterrupt:
        # The signal can land before `_end` has killed anything. Only the first
        # one raises, so nothing stops this.
        if started is not None:
            _end(started)
        raise
    return printed if started.returncode == 0 else None


def _git(folder: Path, *args: str, stdin: str | None = None) -> str | None:
    return _ran_git(folder, args, stdin, text=True)


def program(root: Path) -> str:
    """Give the program that is run as `claude`: the git config key `asdlc.claude`."""
    return git.setting(root, "asdlc.claude") or shutil.which("claude") or "claude"


def installed_record() -> str | None:
    """Give Claude Code's record of installed plugins; None when there is none."""
    path = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    return path.read_text() if path.is_file() else None


def _lock_files(inside: Path) -> Callable[[str, list[str]], set[str]]:
    """Give a `copytree` ignore that leaves out the files ending `.lock` in `inside`.

    Git keeps no history in one, and it can vanish after it is listed.
    """

    def ignore(folder: str, names: list[str]) -> set[str]:
        if not Path(folder).is_relative_to(inside):
            return set()
        return {
            name
            for name in names
            if name.endswith(".lock") and not os.path.isdir(os.path.join(folder, name))
        }

    return ignore


def copy_folder(source: Path, target: Path) -> None:
    """Copy a copy, links as links, without the lock files in its `.git`."""
    ignore = _lock_files(source / ".git")
    shutil.copytree(source, target, symlinks=True, ignore=ignore, dirs_exist_ok=True)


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
        # Maintenance runs detached, and would change the copy as it is copied.
        ("config", "maintenance.auto", "false"),
        ("config", "gc.auto", "0"),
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
    ignore = _lock_files(clean / ".git")
    shutil.copytree(clean / ".git", folder / ".git", symlinks=True, ignore=ignore)


def history(folder: Path) -> tuple[str | None, str | None]:
    """Give what `HEAD` and every ref of a repository point at.

    They are what `git rev-parse HEAD` and `git for-each-ref` printed, each None
    when it failed.
    """
    return _git(folder, "rev-parse", "HEAD"), _git(folder, "for-each-ref")


def connected(folder: Path) -> bool:
    """Say whether every object that a repository's history needs is there."""
    return _git(folder, "fsck", "--connectivity-only") is not None


def file_bytes(root: Path, commit: str, path: str) -> bytes | None:
    """Give a file as it is at a commit; None when it is not there."""
    return _ran_git(root, ("cat-file", "blob", f"{commit}:{path}"))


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


def _end(started: subprocess.Popen[Any]) -> None:
    """Kill a program and everything left in its process group."""
    try:
        os.killpg(started.pid, signal.SIGKILL)
    except ProcessLookupError, PermissionError:
        pass
    started.wait()


def _signalled(pid: int, number: signal.Signals) -> None:
    """Signal a process, unless it has gone or may not be signalled."""
    try:
        os.kill(pid, number)
    except ProcessLookupError, PermissionError:
        pass


def _processes() -> str | None:
    """Give every process with its parent, as `ps` prints them; None when it cannot."""
    try:
        done = subprocess.run(
            ["ps", "-A", "-o", "pid=,ppid="],
            capture_output=True,
            text=True,
            timeout=_LISTING_SECONDS,
            # A second Ctrl-C at the terminal must not kill it.
            start_new_session=True,
        )
    except OSError, subprocess.TimeoutExpired:
        return None
    return done.stdout if done.returncode == 0 else None


def _kill_descendants(
    pid: int, descendants: Callable[[str, int], tuple[int, ...]]
) -> None:
    """Stop a program, and kill every process that descends from it.

    Each is stopped before the next listing, so that it starts nothing more, and
    they are listed until a listing shows no new one. The program is left stopped.
    """
    _signalled(pid, signal.SIGSTOP)
    tried: dict[int, None] = {}
    while (listing := _processes()) is not None:
        new = [found for found in descendants(listing, pid) if found not in tried]
        if not new:
            break
        for found in new:
            _signalled(found, signal.SIGSTOP)
            tried[found] = None
    # Children first: a stopped group whose parents have gone is sent SIGCONT.
    for found in reversed(tried):
        _signalled(found, signal.SIGKILL)


def _stop(
    started: subprocess.Popen[Any], descendants: Callable[[str, int], tuple[int, ...]]
) -> None:
    """Kill a program, what descends from it and what is left in its group.

    Its descendants are looked for only while it has not been waited for, as
    until then its pid is its own.
    """
    if started.returncode is not None:
        _end(started)
        return
    # Held: a signal must not leave some of them stopped and not killed.
    with held():
        _kill_descendants(started.pid, descendants)
        _end(started)


def run(
    argv: Sequence[str],
    folder: Path,
    env: Mapping[str, str],
    limit: float,
    refused: Callable[[str], str | None] = lambda line: None,
    up: Callable[[], None] = lambda: None,
    descendants: Callable[[str, int], tuple[int, ...]] = lambda listing, pid: (),
) -> tuple[int | None, tuple[str, ...], str]:
    """Run a program in a folder, and kill what it leaves running.

    Give its exit status, the lines it printed, stdout and stderr together, and
    why it was stopped: empty when it ended by itself. It is stopped after
    `limit` seconds, and as soon as `refused` gives a reason for a line. `up` is
    called once the program has started. `descendants` is handed what `ps` printed
    and the program's pid, and what it gives is killed when the program is
    stopped or interrupted. Output goes to a file, so a child left
    holding it cannot keep this waiting. When it is interrupted, the program is
    killed and `refused` is handed the lines it had not been, before the
    `KeyboardInterrupt` goes on.

    Raises:
        KeyboardInterrupt: when interrupted, after the program is killed.
    """
    with tempfile.TemporaryFile() as out:
        started, lines = None, []
        try:
            try:
                with held():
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
                    # Under the hold: a program that started is always told of.
                    up()
                until, read, pending = time.monotonic() + limit, 0, b""
                why = ""
                while not why:
                    # Held: an interrupt inside `poll` can leave its lock taken,
                    # and the `wait` in `_end` would then never return.
                    with held():
                        done = started.poll() is not None
                    # Read at a position: the program writes to this file at its
                    # own, which a seek here would move under it.
                    while more := os.pread(out.fileno(), _CHUNK, read):
                        pending += more
                        read += len(more)
                    *whole, pending = pending.split(b"\n")
                    if done and pending:
                        whole, pending = [*whole, pending], b""
                    for line in (raw.decode(errors="replace") for raw in whole):
                        # Held: a line is either handed over and counted, or not.
                        with held():
                            lines.append(line)
                            why = why or refused(line) or ""
                    if done:
                        break
                    if time.monotonic() > until:
                        why = why or f"it ran for more than {limit:g} seconds"
                    time.sleep(_WAIT)
            finally:
                if started is not None:
                    _stop(started, descendants)
        except KeyboardInterrupt:
            if started is not None:
                _stop(started, descendants)
                for line in _printed(out.fileno())[len(lines) :]:
                    refused(line)
            raise
        return started.returncode, tuple(lines), why


def present(
    names: Sequence[str], folder: Path, env: Mapping[str, str]
) -> frozenset[str]:
    """Give the program names that are there.

    A name with no slash is there when `sh`, in the folder and with the
    environment, looks it up: a builtin and a keyword count. An absolute path is
    there when a file is at it.
    """

    def there(name: str) -> bool:
        if os.path.isabs(name):
            return os.path.isfile(name)
        argv = ["sh", "-c", 'command -v "$1"', "sh", name]
        status, _, why = run(argv, folder, env, _LOOKUP_SECONDS)
        return status == 0 and not why

    return frozenset(filter(there, set(names)))


def _printed(descriptor: int) -> list[str]:
    """Give every line in a program's output file, the unfinished last one too."""
    data, read = b"", 0
    while more := os.pread(descriptor, _CHUNK, read):
        data += more
        read += len(more)
    *whole, last = data.split(b"\n")
    return [raw.decode(errors="replace") for raw in (*whole, *([last] if last else []))]
