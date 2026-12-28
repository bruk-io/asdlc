"""A program run in a terminal and without one, on real processes.

Each program is a line or two of shell or Python, one for each way of waiting.
"""

import os
import shlex
import sys
from pathlib import Path
from threading import Event, Timer

import pytest

from asdlc.io import rebuild

ENV = {"PATH": os.environ["PATH"], "TERM": "xterm"}

# A program that reads a key at a time, as one with screens does.
RAW = """
import os, select, sys, time, tty
tty.setraw(0)
def say(words): os.write(1, words)
"""

tells = pytest.mark.skipif(
    not rebuild.says_waits(),
    reason="only Linux says what a program waits for, and silence is all there is here",
)


def python(body: str) -> str:
    return shlex.join([sys.executable, "-c", RAW + body])


def typed(line: str, folder: Path, *steps: list[bytes], seconds: float = 20):
    return rebuild.session(line, folder, ENV, steps, seconds, Event())


def test_what_is_written_is_kept_for_each_step(tmp_path):
    body = "say(b'?')\nwhile (key := os.read(0, 1)) != b'q': say(key.upper())\n"
    found = typed(python(body), tmp_path, [b"a", b"b"], [b"c"], [b"q"])
    assert found == rebuild.Session((b"?", b"AB", b"C", b""), 0, False)


def test_a_program_that_still_waits_after_the_last_step_says_so(tmp_path):
    found = typed(python("os.read(0, 1); say(b'x'); os.read(0, 1)"), tmp_path, [b"a"])
    assert found == rebuild.Session((b"", b"x"), None, True)


def test_a_program_that_ends_early_is_typed_no_more(tmp_path):
    body = "os.read(0, 1); say(b'bye'); sys.exit(3)"
    found = typed(python(body), tmp_path, [b"a", b"b"], [b"c"])
    assert found == rebuild.Session((b"", b"bye"), 3, False)


@tells
def test_one_that_is_working_is_not_waiting(tmp_path):
    """The next key would be typed too soon, and the picture taken too early."""
    body = "os.read(0, 1); time.sleep(0.6); say(b'done'); os.read(0, 1); say(b'!')"
    found = typed(python(body), tmp_path, [b"a"], [b"b"])
    assert found.pieces == (b"", b"done", b"!")


@tells
def test_a_short_timed_wait_is_not_one_for_a_key(tmp_path):
    """As ncurses waits a moment after Escape, to see if more of a key comes."""
    body = (
        "os.read(0, 1); select.select([0], [], [], 0.1); say(b'escape'); os.read(0, 1)"
    )
    found = typed(python(body), tmp_path, [b"\x1b"])
    assert found == rebuild.Session((b"", b"escape"), None, True)


def test_one_that_looks_for_a_key_every_moment_is_waiting_in_the_end(tmp_path):
    body = "while not select.select([0], [], [], 0.05)[0]: pass\nsay(os.read(0, 1))"
    found = typed(python(body), tmp_path, [b"a"])
    assert found == rebuild.Session((b"", b"a"), 0, False)


def test_a_line_is_read_whole_by_a_program_that_reads_lines(tmp_path):
    line = 'read first; echo "got $first"; read second; echo "and $second"'
    found = typed(line, tmp_path, [b"a", b"b", b"\r"], [b"c", b"\r"])
    assert found.pieces == (b"", b"ab\r\ngot ab\r\n", b"c\r\nand c\r\n")
    assert found.status == 0


def test_a_program_started_by_another_is_the_one_that_waits(tmp_path):
    body = python("os.read(0, 1); time.sleep(0.1); say(b'x'); os.read(0, 1)")
    found = typed(f"{body}; echo after", tmp_path, [b"a"])
    assert found == rebuild.Session((b"", b"x"), None, True)


def test_silence_is_enough_where_the_system_does_not_say(tmp_path, monkeypatch):
    monkeypatch.setattr(rebuild, "says_waits", lambda: False)
    body = "say(b'?'); say(os.read(0, 1)); os.read(0, 1)"
    found = typed(python(body), tmp_path, [b"a"])
    assert found == rebuild.Session((b"?", b"a"), None, True)


def test_a_program_that_never_asks_is_stopped_when_its_time_is_up(tmp_path):
    found = typed("echo working; exec sleep 60", tmp_path, [b"a"], seconds=0.5)
    assert found == rebuild.Session((b"working\r\n",), None, False)


def test_a_program_that_ends_is_heard_to_its_last_word(tmp_path):
    found = typed("seq 1 5000", tmp_path)
    assert found.pieces[0].endswith(b"\r\n4999\r\n5000\r\n")


def test_the_terminal_is_80_by_24_and_the_programs_own(tmp_path):
    found = typed("stty size; test -c /dev/tty && stty size </dev/tty", tmp_path)
    assert found.pieces == (b"24 80\r\n24 80\r\n",)


def test_a_batch_job_reads_its_input_and_says_how_it_ended(tmp_path):
    line = "cat; echo oh >&2; echo x >made; exit 4"
    found = rebuild.batch(line, tmp_path, ENV, "é\n", 20, Event())
    assert found == (4, "é\n".encode(), b"oh\n")
    assert (tmp_path / "made").read_text() == "x\n"


def test_a_batch_job_is_stopped_when_its_time_is_up(tmp_path):
    found = rebuild.batch("echo a; sleep 60", tmp_path, ENV, "", 0.3, Event())
    assert found == (None, b"a\n", b"")


@pytest.mark.parametrize("terminal", [True, False], ids=["terminal", "batch"])
def test_an_interrupt_stops_a_program_long_before_its_time(tmp_path, terminal):
    stop = Event()
    Timer(0.2, stop.set).start()
    if terminal:
        found = rebuild.session("sleep 60", tmp_path, ENV, [], 60, stop)
        assert (found.status, found.waiting) == (None, False)
    else:
        assert rebuild.batch("sleep 60", tmp_path, ENV, "", 60, stop)[0] is None


@pytest.mark.parametrize("program", ["lpr", "lp"])
def test_what_is_printed_is_kept_in_order(program):
    with rebuild.place() as where:
        env = rebuild.with_programs(ENV, where)
        line = f"echo one | {program}; echo two >a; {program} -s a; : | {program}"
        assert rebuild.batch(line, where.work, env, "", 20, Event())[0] == 0
        assert rebuild.held(where.printed) == (
            ("1", b"one\n"),
            ("2", b"two\n"),
            ("3", b""),
        )
        assert rebuild.held(where.work) == (("a", b"two\n"),)
    assert not where.work.exists()


def test_a_cases_own_files_go_over_the_ones_it_starts_from(tmp_path):
    start, folder = tmp_path / "start", tmp_path / "work"
    (start / "sub").mkdir(parents=True)
    (start / "sub" / "a").write_bytes(b"\xff")
    (start / "b").write_text("old")
    folder.mkdir()
    rebuild.fill(folder, start, {"b": "new", "deep/c": "£"})
    assert rebuild.held(folder) == (
        ("b", b"new"),
        ("deep/c", "£".encode()),
        ("sub/a", b"\xff"),
    )
    assert rebuild.folder_names(tmp_path) == ("start", "work")
    assert rebuild.folder_names(tmp_path / "none") == ()
