"""The copy an eval runs in, and how a program is run in it."""

import contextlib
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from asdlc.io import evals, git
from tests.conftest import commit_files
from tests.conftest import git as run_git

ENV = {"PATH": os.environ["PATH"]}


@pytest.fixture
def copy():
    folder = evals.new_folder()
    yield folder
    evals.remove_folder(folder)


def test_a_copy_holds_the_start_and_todays_configuration_and_nothing_later(
    repository, copy
):
    commit_files(
        repository,
        {"CLAUDE.md": "old", ".asdlc/evals/a.toml": "x", ".claude/old.md": "o"},
        "start",
    )
    start = git.commit_at(repository, "main")
    commit_files(repository, {"CLAUDE.md": "new", "answer.py": "x"}, "answer")
    run_git(repository, "rm", "-q", ".claude/old.md")
    (repository / ".claude").mkdir(exist_ok=True)
    (repository / ".claude" / "settings.local.json").write_text("mine")

    assert evals.make_copy(repository, start, copy)

    assert (copy / "CLAUDE.md").read_text() == "new"
    assert not (copy / "answer.py").exists()
    assert not (copy / ".asdlc" / "evals").exists()
    assert not (copy / ".claude").exists()
    assert not (copy / ".git" / "FETCH_HEAD").exists()
    assert run_git(copy, "remote").strip() == ""
    assert run_git(copy, "rev-parse", "HEAD~1").strip() == start
    assert run_git(copy, "status", "--porcelain").strip() == ""


def _vanishes_once_listed(monkeypatch, path):
    """Delete a file as soon as `os.scandir` has listed the folder holding it."""
    scandir = os.scandir

    @contextlib.contextmanager
    def listed(folder="."):
        with scandir(folder) as listing:
            entries = list(listing)
        # `rmtree` lists by descriptor, which names no path.
        if not isinstance(folder, int) and os.fspath(folder) == str(path.parent):
            path.unlink()
        yield entries

    monkeypatch.setattr(os, "scandir", listed)


def _with_a_lock_file(folder):
    lock = folder / ".git" / "objects" / "maintenance.lock"
    lock.parent.mkdir(parents=True)
    lock.write_text("")
    return lock


def test_a_copy_is_made_when_a_lock_file_in_git_vanishes(tmp_path, monkeypatch):
    source, target = tmp_path / "source", tmp_path / "target"
    lock = _with_a_lock_file(source)
    (source / "uv.lock").write_text("pinned")
    _vanishes_once_listed(monkeypatch, lock)

    evals.copy_folder(source, target)

    assert not lock.exists()
    assert not (target / ".git" / "objects" / "maintenance.lock").exists()
    assert (target / "uv.lock").read_text() == "pinned"


def test_git_is_restored_when_a_lock_file_in_it_vanishes(tmp_path, monkeypatch):
    clean, folder = tmp_path / "clean", tmp_path / "folder"
    lock = _with_a_lock_file(clean)
    (clean / ".git" / "HEAD").write_text("ref")
    folder.mkdir()
    _vanishes_once_listed(monkeypatch, lock)

    evals.restore_git(folder, clean)

    assert not lock.exists()
    assert not (folder / ".git" / "objects" / "maintenance.lock").exists()
    assert (folder / ".git" / "HEAD").read_text() == "ref"


def test_making_a_copy_starts_no_maintenance(repository, copy, tmp_path, monkeypatch):
    commit_files(repository, {"answer.py": "x"}, "start")
    start = git.commit_at(repository, "main")
    settings, trace = tmp_path / "gitconfig", tmp_path / "trace"
    settings.write_text("[maintenance]\n\tauto = true\n[gc]\n\tauto = 1\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_TRACE2_EVENT", str(trace))

    assert evals.make_copy(repository, start, copy)

    events = [json.loads(line) for line in trace.read_text().splitlines()]
    started = [e["argv"] for e in events if e["event"] == "child_start"]
    assert started, "the trace holds no child process, so it shows nothing"
    assert not [a for a in started if {"maintenance", "gc"} & set(a)]


def _persons(repository):
    """Give the branches, index, work tree and object files of a repository."""
    objects = repository / ".git" / "objects"
    return (
        run_git(repository, "for-each-ref"),
        run_git(repository, "ls-files", "-s"),
        evals.manifest(repository),
        sorted(path for path in objects.rglob("*") if path.is_file()),
    )


def _made(folder):
    """Give what a copy holds: its tree, the commit before it, files and remotes."""
    return (
        run_git(folder, "rev-parse", "HEAD^{tree}"),
        run_git(folder, "rev-parse", "HEAD~1"),
        evals.manifest(folder),
        run_git(folder, "remote"),
    )


@pytest.mark.parametrize("staged", [False, True], ids=["clean", "staged"])
@pytest.mark.parametrize(
    ("variable", "named"),
    [
        ("GIT_DIR", ".git"),
        ("GIT_WORK_TREE", "."),
        ("GIT_INDEX_FILE", ".git/index"),
        ("GIT_OBJECT_DIRECTORY", ".git/objects"),
        ("GIT_COMMON_DIR", ".git"),
    ],
)
def test_an_inherited_repository_variable_does_not_reach_a_copy(
    repository, copy, monkeypatch, variable, named, staged
):
    commit_files(repository, {"CLAUDE.md": "rules", "answer.py": "x"}, "start")
    if staged:
        (repository / "answer.py").write_text("y")
        run_git(repository, "add", "answer.py")
    start = git.commit_at(repository, "main")
    other = evals.new_folder()
    try:
        assert evals.make_copy(repository, start, other)
        before = _persons(repository)

        with monkeypatch.context() as patch:
            patch.setenv(variable, str(repository / named))
            made = evals.make_copy(repository, start, copy)

        assert _persons(repository) == before
        assert made
        assert (copy / ".git").is_dir()
        assert _made(copy) == _made(other)
        assert run_git(copy, "remote") == ""
        assert run_git(copy, "rev-parse", "HEAD~1").strip() == start
        head = run_git(copy, "rev-parse", "HEAD")
        assert run_git(copy, "rev-list", "--all", f"^{start}") == head
    finally:
        evals.remove_folder(other)


def test_a_write_that_a_link_would_send_outside_the_copy_is_refused(copy, tmp_path):
    (copy / "tests").symlink_to(tmp_path)

    assert not evals.write_files(copy, {"a": b"x", "tests/t.py": b"x"})

    assert not (tmp_path / "t.py").exists()
    assert not (copy / "a").exists()


def test_a_manifest_sees_links_and_leaves_git_out(copy):
    (copy / ".git").mkdir()
    (copy / ".git" / "config").write_text("x")
    (copy / "a").write_text("x")
    (copy / "out").symlink_to("/")

    assert sorted(evals.manifest(copy)) == ["a", "out"]


def test_what_a_program_leaves_running_is_killed_with_it(copy):
    status, lines, why = evals.run(
        ["sh", "-c", "(sleep 1; echo late > late) & echo hi"], copy, ENV, 30
    )
    time.sleep(1.5)

    assert (status, lines, why) == (0, ("hi",), "")
    assert not (copy / "late").exists()


@pytest.mark.parametrize(
    ("limit", "refused", "why"),
    [
        (0.3, lambda line: None, "more than 0.3 seconds"),
        (30, lambda line: "no" if line == "go" else None, "no"),
    ],
)
def test_a_program_is_stopped_at_its_limit_or_on_a_line_refused(
    copy, limit, refused, why
):
    began = time.monotonic()
    _, _, said = evals.run(["sh", "-c", "echo go; sleep 20"], copy, ENV, limit, refused)

    assert why in said
    assert time.monotonic() - began < 10


def test_no_line_is_lost_while_a_program_writes_as_it_is_read(copy, monkeypatch):
    monkeypatch.setattr(evals, "_WAIT", 0.001)
    script = "i=0; while [ $i -lt 60000 ]; do echo $i; i=$((i+1)); done"

    _, lines, _ = evals.run(["sh", "-c", script], copy, ENV, 60)

    assert lines == tuple(map(str, range(60000)))


SIGNALS = [signal.SIGINT, signal.SIGTERM, signal.SIGHUP]
# A program that starts a child, says who both are and signals what started it.
LEAVES_A_CHILD = 'sleep 60 & echo "$! $$" > "$PIDS"; kill -{} $PPID; wait'


@pytest.fixture
def handlers():
    """Start from the handlers Python has, whatever the runner was started with."""
    starting = {
        signal.SIGINT: signal.default_int_handler,
        signal.SIGTERM: signal.SIG_DFL,
        signal.SIGHUP: signal.SIG_DFL,
    }
    before = {number: signal.signal(number, to) for number, to in starting.items()}
    yield starting
    for number, handler in before.items():
        signal.signal(number, handler)


def _gone(pid):
    until = time.monotonic() + 10
    while time.monotonic() < until:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.01)
    return False


def _assert_none_left(pids):
    child, parent = map(int, pids.read_text().split())
    assert _gone(child)
    assert _gone(parent)


@pytest.mark.parametrize("sent", SIGNALS)
def test_a_signal_leaves_neither_a_program_nor_its_child(
    copy, tmp_path, handlers, sent
):
    pids = tmp_path / "pids"
    script = LEAVES_A_CHILD.format(sent.value)

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        evals.run(["sh", "-c", script], copy, {**ENV, "PIDS": str(pids)}, 30)

    _assert_none_left(pids)
    assert evals.took_a_signal()
    assert {number: signal.getsignal(number) for number in SIGNALS} == handlers


@pytest.mark.parametrize(
    "call",
    [
        lambda folder: evals.ignores(folder, "a"),
        lambda folder: evals.file_bytes(folder, "main", "a"),
    ],
    ids=["_git", "file_bytes"],
)
@pytest.mark.parametrize("sent", SIGNALS)
def test_a_signal_leaves_neither_git_nor_what_git_started(
    copy, tmp_path, monkeypatch, handlers, sent, call
):
    pids = tmp_path / "pids"
    stand_in = tmp_path / "git"
    stand_in.write_text(f"#!/bin/sh\n{LEAVES_A_CHILD.format(sent.value)}\n")
    stand_in.chmod(0o755)
    evals._repository_variables()  # asked of the real git, once
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("PIDS", str(pids))

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        call(copy)

    _assert_none_left(pids)


def test_a_signal_ignored_on_entry_stays_ignored(handlers):
    signal.signal(signal.SIGHUP, signal.SIG_IGN)

    with evals.interruptible():
        assert signal.getsignal(signal.SIGHUP) == signal.SIG_IGN
        signal.raise_signal(signal.SIGHUP)

    assert not evals.took_a_signal()
    assert signal.getsignal(signal.SIGHUP) == signal.SIG_IGN


def test_a_second_signal_does_not_stop_the_clean_up_of_the_first(handlers):
    cleaned = []

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        try:
            signal.raise_signal(signal.SIGINT)
        finally:
            for again in SIGNALS:
                signal.raise_signal(again)
            cleaned.append(True)

    assert cleaned == [True]


def test_a_held_signal_is_acted_on_at_the_end_of_the_block(handlers):
    reached = []

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        with evals.held():
            with evals.held():
                signal.raise_signal(signal.SIGTERM)
            reached.append("after the inner block")
        reached.append("after the outer block")

    assert reached == ["after the inner block"]


def test_a_hold_outside_interruptible_does_nothing(handlers):
    with pytest.raises(KeyboardInterrupt), evals.held():
        signal.raise_signal(signal.SIGINT)
        raise AssertionError("the signal was held")


def test_an_interrupted_run_hands_over_each_line_not_yet_handed_over(copy, handlers):
    handed = []

    def refused(line):
        handed.append(line)
        if line == "a":
            # `printf` may write the lines in more than one write, so the
            # interrupt waits for the marker the program makes after the last.
            until = time.monotonic() + 20
            while not (copy / "written").exists():
                if time.monotonic() > until:
                    pytest.fail("the program did not finish writing its lines")
                time.sleep(0.01)
            signal.raise_signal(signal.SIGTERM)
            return None
        return "ignored once interrupted"

    script = "printf 'a\\nb\\nc'; touch written; sleep 60"

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        evals.run(["sh", "-c", script], copy, ENV, 30, refused)

    assert handed == ["a", "b", "c"]


def test_run_says_a_program_is_up_only_when_it_was_started(copy):
    said = []

    evals.run(["true"], copy, ENV, 30, up=lambda: said.append("true"))
    evals.run(["./missing"], copy, ENV, 30, up=lambda: said.append("missing"))

    assert said == ["true"]


def test_a_signal_while_a_program_starts_still_ends_it(copy, monkeypatch, handlers):
    started, said = [], []
    popen = subprocess.Popen

    def signalled(*args, **kwargs):
        started.append(popen(*args, **kwargs))
        signal.raise_signal(signal.SIGTERM)
        return started[-1]

    monkeypatch.setattr(subprocess, "Popen", signalled)

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        evals.run(["sleep", "60"], copy, ENV, 30, up=lambda: said.append("up"))

    assert said == ["up"]
    assert started[0].returncode == -signal.SIGKILL


def test_a_first_signal_as_a_program_is_ended_leaves_nothing(
    copy, tmp_path, monkeypatch, handlers
):
    pids = tmp_path / "pids"
    end, calls = evals._end, []

    def signalled(started):
        calls.append(started)
        if len(calls) == 1:
            signal.raise_signal(signal.SIGINT)
        end(started)

    monkeypatch.setattr(evals, "_end", signalled)
    script = 'sleep 60 & echo "$! $$" > "$PIDS"'

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        evals.run(["sh", "-c", script], copy, {**ENV, "PIDS": str(pids)}, 30)

    _assert_none_left(pids)


# A child that moves to a group of its own, and only then says its pid.
OWN_GROUP = (
    "import os, sys, time; os.setpgrp(); said = sys.argv[1]; "
    "open(said + '.part', 'w').write(str(os.getpid())); "
    "os.replace(said + '.part', said); time.sleep(60)"
)
STARTS_ONE = (
    '"$PYTHON" -c "$OWN_GROUP" "$PIDS" & while [ ! -e "$PIDS" ]; do sleep 0.02; done; '
)


def _children(listing, pid):
    pairs = [tuple(map(int, line.split())) for line in listing.splitlines()]
    found = [pid]
    for parent in found:
        found += [child for child, of in pairs if of == parent]
    return tuple(found[1:])


@pytest.fixture
def apart(copy, tmp_path):
    """Run a program that starts a child in a group of its own, then does `then`."""
    pids = tmp_path / "apart"
    env = {**ENV, "PIDS": str(pids), "PYTHON": sys.executable, "OWN_GROUP": OWN_GROUP}

    def ran(then, limit=30, refused=lambda line: None):
        argv = ["sh", "-c", f"{STARTS_ONE}{then}; wait"]
        return evals.run(argv, copy, env, limit, refused, descendants=_children)

    yield ran, lambda: int(pids.read_text())
    if pids.exists():
        with contextlib.suppress(ProcessLookupError):
            os.kill(int(pids.read_text()), signal.SIGKILL)


@pytest.fixture
def bystander():
    """Start a program that no run started."""
    started = subprocess.Popen(["sleep", "60"], start_new_session=True)
    yield started
    started.kill()
    started.wait()


@pytest.mark.parametrize("sent", SIGNALS)
def test_a_signal_also_ends_a_child_in_a_group_of_its_own(
    apart, bystander, handlers, sent
):
    ran, child = apart

    with pytest.raises(KeyboardInterrupt), evals.interruptible():
        ran(f"kill -{sent.value} $PPID")

    assert _gone(child())
    assert bystander.poll() is None


@pytest.mark.parametrize(
    ("then", "limit", "why"),
    [("true", 5, "more than 5 seconds"), ("echo go", 30, "no")],
    ids=["time limit", "refused line"],
)
def test_a_stop_also_ends_a_child_in_a_group_of_its_own(
    apart, bystander, then, limit, why
):
    ran, child = apart

    _, _, said = ran(then, limit, lambda line: "no" if line == "go" else None)

    assert why in said
    assert _gone(child())
    assert bystander.poll() is None


def test_with_no_ps_the_programs_group_is_still_killed(apart, tmp_path, monkeypatch):
    ran, _ = apart
    member = tmp_path / "member"
    # Only `ps` is looked for on this: the program has the `PATH` it was given.
    monkeypatch.setenv("PATH", str(tmp_path))

    status, _, said = ran(
        f'sleep 60 & echo $! > "{member}"; echo go',
        refused=lambda line: "no" if line == "go" else None,
    )

    assert (status, said) == (-signal.SIGKILL, "no")
    assert _gone(int(member.read_text()))


@pytest.fixture
def original(repository, copy):
    """Make a copy of a repository, to be copied and then damaged."""
    commit_files(repository, {"a.txt": "held"}, "start")
    assert evals.make_copy(repository, git.commit_at(repository, "main"), copy)
    return copy


@pytest.fixture
def second(original):
    folder = evals.new_folder()
    evals.copy_folder(original, folder)
    yield folder
    evals.remove_folder(folder)


def test_a_deleted_object_is_reported_in_a_copy(original, second):
    # Committed here so that the object is sure to be a loose one.
    commit_files(second, {"b.txt": "only here"}, "more")
    blob = run_git(second, "rev-parse", "HEAD:b.txt").strip()
    assert evals.connected(second)

    (second / ".git" / "objects" / blob[:2] / blob[2:]).unlink()

    assert not evals.connected(second)


def test_a_deleted_branch_is_reported_in_a_copy(original, second):
    whole = evals.history(original)
    assert None not in whole
    assert evals.history(second) == whole

    (second / ".git" / "refs" / "heads" / "main").unlink()

    assert evals.history(second) == (None, "")


def test_a_program_is_there_when_sh_finds_it_or_a_file_is_at_its_path(tmp_path):
    (tmp_path / "bin").mkdir()
    tool = tmp_path / "bin" / "tool"
    tool.write_text("#!/bin/sh\n")
    tool.chmod(0o755)
    env = {"PATH": f"bin{os.pathsep}{ENV['PATH']}"}
    there = ["cd", "if", "sh", "tool", str(tool)]
    missing = ["jsut", str(tmp_path / "jsut"), str(tmp_path / "bin")]

    assert evals.present([*there, *missing], tmp_path, env) == frozenset(there)
