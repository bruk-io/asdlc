"""One case run on one side: its folder, its program, and what the program left."""

import contextlib
import os
import platform
import pty
import select
import shutil
import signal
import struct
import subprocess
import tempfile
import termios
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fcntl import ioctl
from pathlib import Path
from threading import Event

_TICK = 0.003
_STILL = 3  # ticks with nothing written before a sleeping program is believed
_PAUSING = 0.3  # how long a wait with a time limit lasts before it is one for a key
_UNMOVED = 1.0  # how long a key may leave a program asleep before it was ignored
_SILENCE = 0.25  # stands in for all of it where the system does not say
_BLOCKS = 100_000  # the most a program may write to one file, in blocks of 512 bytes

# The calls a program waits for a key in, and which argument is a time limit: a
# number of milliseconds, an address (0 for none), or None for a call without one.
_CALLS: dict[str, dict[int, tuple[int, str] | None]] = {
    "x86_64": {
        0: None,  # read
        7: (2, "number"),  # poll
        23: (4, "address"),  # select
        232: (3, "number"),  # epoll_wait
        270: (4, "address"),  # pselect6
        271: (2, "address"),  # ppoll
        281: (3, "number"),  # epoll_pwait
    },
    "aarch64": {
        22: (3, "number"),  # epoll_pwait
        63: None,  # read
        72: (4, "address"),  # pselect6
        73: (2, "address"),  # ppoll
    },
}

_PRINTER = """#!/bin/sh
# Stands in for a printer: each thing printed is kept as a file, 1, 2 and so on.
number=$(($(ls "$ASDLC_PRINTED" | wc -l) + 1))
for given in "$@"; do
    [ -f "$given" ] && cat -- "$given" >>"$ASDLC_PRINTED/$number"
done
[ -f "$ASDLC_PRINTED/$number" ] || cat >"$ASDLC_PRINTED/$number"
"""


@dataclass(frozen=True)
class Place:
    """The folders of one run. The program starts in `work`, and sees no other."""

    work: Path
    programs: Path
    printed: Path


@dataclass(frozen=True)
class Session:
    """What a program wrote before each step and after the last, and how it ended.

    `status` is None when it had to be stopped. `waiting` says it was then waiting
    for a key, and otherwise its time was up.
    """

    pieces: tuple[bytes, ...]
    status: int | None
    waiting: bool


@contextlib.contextmanager
def place() -> Iterator[Place]:
    """Make the folders of a run, with the printer's stand-in, and remove them."""
    with tempfile.TemporaryDirectory(
        prefix="asdlc-rebuild-", ignore_cleanup_errors=True
    ) as made:
        top = Path(made).resolve()
        found = Place(top / "work", top / "programs", top / "printed")
        for folder in (found.work, found.programs, found.printed):
            folder.mkdir()
        for name in ("lpr", "lp"):
            program = found.programs / name
            program.write_text(_PRINTER)
            program.chmod(0o755)
        yield found


def fill(folder: Path, start: Path | None, files: Mapping[str, str]) -> None:
    """Put a case's files in its folder: the prepared ones, then its own text."""
    if start is not None:
        shutil.copytree(start, folder, dirs_exist_ok=True)
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())


def held(folder: Path) -> tuple[tuple[str, bytes], ...]:
    """Read every file under a folder as `(path from it, bytes)`."""
    found = sorted(path for path in folder.rglob("*") if path.is_file())
    return tuple((p.relative_to(folder).as_posix(), p.read_bytes()) for p in found)


def folder_names(folder: Path) -> tuple[str, ...]:
    """Name the folders directly in a folder; none when it is not there."""
    if not folder.is_dir():
        return ()
    return tuple(sorted(path.name for path in folder.iterdir() if path.is_dir()))


def with_programs(env: Mapping[str, str], where: Place) -> dict[str, str]:
    """Give a run's variables, with the printer's stand-in first on its `PATH`."""
    path = env.get("PATH", os.defpath)
    return {
        **env,
        "PATH": f"{where.programs}{os.pathsep}{path}",
        "ASDLC_PRINTED": str(where.printed),
    }


def _kill(program: subprocess.Popen) -> None:
    """Kill a program and what is left in its group."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(program.pid, signal.SIGKILL)
    program.wait()


def batch(
    line: str,
    folder: Path,
    env: Mapping[str, str],
    given: str,
    seconds: float,
    stop: Event,
) -> tuple[int | None, bytes, bytes]:
    """Run a line without a terminal: its status, its output and its errors.

    The status is None when its time was up, or `stop` was set.
    """
    with (
        tempfile.TemporaryFile() as reads,
        tempfile.TemporaryFile() as writes,
        tempfile.TemporaryFile() as errors,
    ):
        reads.write(given.encode())
        reads.seek(0)
        program = subprocess.Popen(
            ["sh", "-c", f'ulimit -f {_BLOCKS}; exec sh -c "$0"', line],
            cwd=folder,
            env=dict(env),
            stdin=reads,
            stdout=writes,
            stderr=errors,
            start_new_session=True,
        )
        status, end = None, time.monotonic() + seconds
        try:
            while status is None and time.monotonic() < end and not stop.is_set():
                with contextlib.suppress(subprocess.TimeoutExpired):
                    status = program.wait(0.05)
        finally:
            _kill(program)
        writes.seek(0)
        errors.seek(0)
        return status, writes.read(), errors.read()


def _children(pid: int) -> list[int]:
    """Give the processes a process started and that are still there."""
    found: list[int] = []
    for tasks in Path(f"/proc/{pid}/task").glob("*/children"):
        found += map(int, tasks.read_text().split())
    return found


def _last_started(pid: int) -> list[int]:
    """Give the processes under one that have started none themselves."""
    children = _children(pid)
    return [last for child in children for last in _last_started(child)] or [pid]


def _wait_of(pid: int) -> str:
    """Say how a process waits: `key`, `pause` for a time limit, or `` for neither."""
    said = Path(f"/proc/{pid}/syscall").read_text().split()
    calls = _CALLS[platform.machine()]
    if not said[0].isdigit() or int(said[0]) not in calls:
        return ""
    limit = calls[int(said[0])]
    if limit is None:
        read_from = os.readlink(f"/proc/{pid}/fd/{int(said[1], 16)}")
        return "key" if read_from.startswith(("/dev/pts/", "/dev/tty")) else ""
    position, kind = limit
    value = int(said[1 + position], 16)
    forever = value == 0 if kind == "address" else value & 0x80000000 != 0
    return "key" if forever else "pause"


def _slept(pid: int) -> int:
    """Count how often a process has gone to sleep: a key it takes adds one."""
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("voluntary_ctxt_switches"):
            return int(line.split()[1])
    return 0


type _Sleep = tuple[str, tuple[tuple[int, int], ...]]


def _sleep(pid: int) -> _Sleep | None:
    """Say how a program waits, and how often each part of it has gone to sleep.

    A shell or a launcher waits for what it started, so only the last started
    count. One that is running, or waits for anything else, is not waiting. None
    where the system does not say, or the program is just ending.
    """
    try:
        last = _last_started(pid)
        waits = [_wait_of(one) for one in last]
        slept = tuple((one, _slept(one)) for one in last)
    except OSError, IndexError, ValueError:
        return None
    if "" in waits:
        return "", slept
    return ("key" if "key" in waits else "pause"), slept


def says_waits() -> bool:
    """Say whether this system tells what call a program sleeps in."""
    return platform.machine() in _CALLS and Path("/proc/self/syscall").is_file()


class _Terminal:
    """A program in a terminal of its own."""

    def __init__(
        self, line: str, folder: Path, env: Mapping[str, str], end: float, stop: Event
    ) -> None:
        self.master, self.slave = pty.openpty()
        ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        # The shell opens the terminal by name, which makes it the session's own.
        opened = f'exec <>"$1" >&0 2>&0; ulimit -f {_BLOCKS}; exec sh -c "$0"'
        self.program = subprocess.Popen(
            ["sh", "-c", opened, line, os.ttyname(self.slave)],
            cwd=folder,
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.end, self.stop = end, stop
        self.sure = says_waits()

    def close(self) -> None:
        _kill(self.program)
        os.close(self.master)
        if self.slave >= 0:
            os.close(self.slave)

    def _read(self, wait: float) -> bytes:
        if not select.select([self.master], [], [], wait)[0]:
            return b""
        with contextlib.suppress(OSError):  # how Linux says the other end is closed
            return os.read(self.master, 1 << 16)
        return b""

    def _rest(self) -> bytes:
        """Give what an ended program wrote last. Closing its end brings it all."""
        os.close(self.slave)
        self.slave = -1
        found = b""
        while more := self._read(1):
            found += more
        return found

    def press(self, key: bytes) -> tuple[_Sleep | None, bool]:
        """Type a key. Give how the program slept before, and if it is to wake.

        One that reads whole lines sleeps on until the line is ended.
        """
        before = _sleep(self.program.pid) if self.sure else None
        by_line = termios.tcgetattr(self.slave)[3] & termios.ICANON
        os.write(self.master, key)
        return before, not by_line or key in (b"\r", b"\n")

    def settle(self, before: _Sleep | None, wakes: bool) -> tuple[bytes, bool]:
        """Read until the program waits for a key, has ended, or its time is up.

        Give what it wrote, and whether it is waiting.
        """
        written, still = b"", 0
        since = time.monotonic()
        while time.monotonic() < self.end and not self.stop.is_set():
            if more := self._read(_TICK):
                written += more
                still, since = 0, time.monotonic()
                continue
            if self.program.poll() is not None:
                return written + self._rest(), False
            quiet = time.monotonic() - since
            still = still + 1 if self._asks(before, wakes, quiet) else 0
            if still >= _STILL:
                return written, True
        return written, False

    def _asks(self, before: _Sleep | None, wakes: bool, quiet: float) -> bool:
        """Say whether the program looks to be waiting for a key just now."""
        if not self.sure:
            return quiet >= _SILENCE
        now = _sleep(self.program.pid)
        if now is None or not now[0]:
            return False
        if before is not None and wakes and now[1] == before[1]:
            # It has not woken for the key yet, or never will.
            return quiet >= _UNMOVED
        return now[0] == "key" or quiet >= _PAUSING


def session(
    line: str,
    folder: Path,
    env: Mapping[str, str],
    steps: Sequence[Sequence[bytes]],
    seconds: float,
    stop: Event,
) -> Session:
    """Run a line in a terminal, and type each key once it waits for one.

    What is still running after the last step is killed, or once its time is up
    or `stop` is set.
    """
    terminal = _Terminal(line, folder, env, time.monotonic() + seconds, stop)
    try:
        written, waiting = terminal.settle(None, wakes=False)
        pieces = [written]
        for step in steps:
            if not waiting:
                break
            written = b""
            for key in step:
                before, wakes = terminal.press(key)
                more, waiting = terminal.settle(before, wakes)
                written += more
                if not waiting:
                    break
            pieces.append(written)
        return Session(tuple(pieces), terminal.program.poll(), waiting)
    finally:
        terminal.close()
