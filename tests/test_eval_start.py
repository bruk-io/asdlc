"""`asdlc eval start`, on a real repository with a stand-in for `claude`."""

import contextlib
import functools
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from asdlc.domain.evals import run_limit
from asdlc.io import evals
from tests.conftest import commit_files, git

INIT = {
    "type": "system",
    "subtype": "init",
    "mcp_servers": [],
    "tools": ["Bash"],
    "model": "m-1",
}
RESULT = {"type": "result", "total_cost_usd": 0.5, "is_error": False}
# A child that moves to a group of its own, as a command of `claude`'s does, and
# only then says its pid.
OWN_GROUP = (
    "import os, sys, time; os.setpgrp(); said = sys.argv[1]; "
    'open(said + ".part", "w").write(str(os.getpid())); '
    'os.replace(said + ".part", said); time.sleep(600)'
)


def starts_apart(said: Path) -> str:
    """Give the shell that starts that child, and waits until it has said its pid."""
    return (
        f"'{sys.executable}' -c '{OWN_GROUP}' '{said}' & "
        f"while [ ! -e '{said}' ]; do sleep 0.02; done"
    )


@pytest.fixture
def apart(tmp_path):
    """Give where the child in a group of its own says its pid, and end it after."""
    said = tmp_path / "apart"
    yield said
    if said.exists():
        with contextlib.suppress(ProcessLookupError):
            os.kill(int(said.read_text()), signal.SIGKILL)


@pytest.fixture
def replay(repository, tmp_path_factory):
    """Set up a case that wants `done.txt`, and a `claude` that does `action`."""
    # Outside the repository, so what the stand-in records is not in its checkout.
    seen = tmp_path_factory.mktemp("seen")
    (seen / ".claude-plugin").mkdir()
    (seen / ".claude-plugin" / "plugin.json").write_text('{"version": "9.9"}')
    commit_files(repository, {".gitignore": "build/\n"}, "ignore build")
    start = git(repository, "rev-parse", "HEAD").strip()
    program = seen / "claude"
    git(repository, "config", "asdlc.claude", str(program))

    def made(
        action: str,
        check: str = "test -f done.txt",
        mode: str = "default",
        cost: float = 0.5,
        graded: str = "",
        more: tuple[str, ...] = (),
        may_change: tuple[str, ...] = ("done.txt",),
    ):
        checks = [f"echo ran >> {seen}/checks; {check}", *more]
        cases = repository / ".asdlc" / "evals"
        cases.mkdir(parents=True, exist_ok=True)
        (cases / "a.toml").write_text(
            f'from = "{start}"\nprompt = "Do it"\nchecks = {json.dumps(checks)}\n'
            f"may_change = {json.dumps(may_change)}\n"
            + (f'graded_at = "{graded}"\ngrading = ["grade.sh"]\n' if graded else "")
        )
        program.write_text(
            "#!/bin/sh\n"
            f"env | cut -d= -f1 > {seen}/env\n"
            f"printf '%s\\n' \"$@\" > {seen}/args\n"
            f"echo '{json.dumps(INIT | {'permissionMode': mode})}'\n"
            f"{action}\n"
            f"echo '{json.dumps(RESULT | {'total_cost_usd': cost})}'\n"
        )
        program.chmod(0o755)

    def start_eval(*args: str):
        given = ["eval", "start", "--root", str(repository)]
        done = CliRunner().invoke(cli, [*given, "--plugin-dir", str(seen), *args])
        # pytest shows this only when the test fails.
        print(done.stdout)
        print(done.stderr)
        # A `SystemExit` is what `CliRunner` keeps for an exit status, not a crash.
        if done.exception and not isinstance(done.exception, SystemExit):
            traceback.print_exception(*done.exc_info, file=sys.stdout)
        return done

    return made, start_eval, seen


def verdict(done) -> list[str]:
    return done.stdout.split("\t")[:3]


def test_a_run_that_does_the_task_passes_and_the_checkout_is_left_as_it_was(
    replay, repository, monkeypatch
):
    made, start_eval, seen = replay
    made("echo x > done.txt")
    monkeypatch.setenv("API_TOKEN", "secret")
    before = git(repository, "status", "--porcelain"), git(repository, "rev-parse", "@")

    done = start_eval()

    assert (done.exit_code, verdict(done)) == (0, ["a", "passed", "$0.50"])
    assert "passed 1 of 1 (100%), spent $0.50" in done.stderr
    assert "API_TOKEN" not in (seen / "env").read_text()
    assert "--strict-mcp-config" in (seen / "args").read_text()
    after = git(repository, "status", "--porcelain"), git(repository, "rev-parse", "@")
    assert after == before


@pytest.mark.parametrize(
    ("action", "why", "checked"),
    [
        ("true", "exited 1", 2),
        ("echo x > done.txt; echo x > other.txt", "changed other.txt", 1),
        ("echo x > done.txt; echo x >> .gitignore", "changed .gitignore", 1),
    ],
)
def test_a_run_that_does_not_fails(replay, action, why, checked):
    made, start_eval, seen = replay
    made(action)

    done = start_eval()

    assert (done.exit_code, verdict(done)[1]) == (1, "failed")
    assert why in done.stdout
    assert (seen / "checks").read_text().count("ran") == checked


def test_an_ignored_file_a_run_wrote_is_gone_before_the_checks(replay):
    made, start_eval, _ = replay
    made(
        "echo x > done.txt; mkdir -p build/deep/empty; echo x > build/deep/steer",
        "test -f done.txt && test ! -e build",
    )

    assert verdict(start_eval())[1] == "passed"


def test_a_case_whose_checks_pass_untouched_is_refused_and_nothing_is_run(replay):
    made, start_eval, seen = replay
    made("true", "true")

    done = start_eval("--runs", "3")

    assert (done.exit_code, done.stdout.count("refused")) == (1, 1)
    assert not (seen / "args").exists()


def test_a_check_that_names_a_missing_program_refuses_before_anything_runs(replay):
    made, start_eval, seen = replay
    made("echo x > done.txt", more=("jsut test",))

    done = start_eval("--runs", "3")

    assert (done.exit_code, verdict(done)) == (1, ["a", "refused", "$0.00"])
    assert "`jsut test` names `jsut`, and there is no such program" in done.stdout
    assert not (seen / "checks").exists()
    assert not (seen / "args").exists()


def test_a_check_that_does_not_finish_untouched_refuses_the_case(replay, monkeypatch):
    made, start_eval, seen = replay
    made("echo x > done.txt", more=("exec sleep 60",))
    monkeypatch.setattr("asdlc.cli._CHECK_SECONDS", 3)

    done = start_eval()

    assert (done.exit_code, verdict(done)) == (1, ["a", "refused", "$0.00"])
    assert "`exec sleep 60` on the untouched copy: it ran for more than" in done.stdout
    assert not (seen / "args").exists()


def test_a_check_that_calls_a_script_the_run_creates_is_run_and_passes(replay):
    made, start_eval, _ = replay
    made(
        "printf '#!/bin/sh\\nexit 0\\n' > made.sh; chmod +x made.sh",
        "./made.sh",
        may_change=("made.sh",),
    )

    done = start_eval()

    assert (done.exit_code, verdict(done)[1]) == (0, "passed")


def test_a_file_in_git_that_cannot_be_copied_ends_the_command_before_any_run(
    replay, monkeypatch
):
    made, start_eval, seen = replay
    made("echo x > done.txt")
    make_copy = evals.make_copy

    def with_a_pipe(source, start, folder):
        copied = make_copy(source, start, folder)
        os.mkfifo(folder / ".git" / "pipe")
        return copied

    monkeypatch.setattr(evals, "make_copy", with_a_pipe)

    done = start_eval()

    assert done.exit_code != 0
    assert "is a named pipe" in str(done.exception)
    assert not (seen / "checks").exists()
    assert not (seen / "args").exists()


def test_a_run_that_is_not_isolated_is_stopped_and_fails(replay):
    made, start_eval, _ = replay
    made("sleep 20; echo x > done.txt", mode="acceptEdits")

    done = start_eval()

    assert (verdict(done)[1], "permission mode" in done.stdout) == ("failed", True)


@pytest.mark.parametrize("stopped_by", ["its time limit", "a line it printed"])
def test_a_stopped_run_leaves_no_child_in_a_group_of_its_own(
    replay, apart, monkeypatch, stopped_by
):
    made, start_eval, _ = replay
    then, why = "true", "it ran for more than 5 seconds"
    if stopped_by == "a line it printed":
        # A second first line, printed once the child is up.
        then = f"echo '{json.dumps(INIT | {'permissionMode': 'acceptEdits'})}'"
        why = "permission mode"
    else:
        monkeypatch.setattr("asdlc.cli._RUN_SECONDS", 5)
    made(f"{starts_apart(apart)}; {then}; sleep 600")

    done = start_eval()

    assert (verdict(done)[1], why in done.stdout) == ("failed", True)
    assert waited(lambda: not running(int(apart.read_text())), 10)


def test_no_run_starts_that_could_pass_the_ceiling(replay):
    made, start_eval, _ = replay
    made("echo x > done.txt")

    done = start_eval("--runs", "2", "--max-cost-usd", "1.6", "--threshold", "0.5")

    assert done.exit_code == 0
    assert [line.split("\t")[1] for line in done.stdout.splitlines()] == [
        "passed",
        "not run",
    ]


@pytest.mark.parametrize(
    ("action", "expected"),
    [("echo right > done.txt", "passed"), ("echo wrong > done.txt", "failed")],
)
def test_grading_files_are_added_for_the_checks_and_not_before_the_run(
    replay, repository, action, expected
):
    made, start_eval, seen = replay
    commit_files(repository, {"grade.sh": "grep -q right done.txt\n"}, "grading")
    graded = git(repository, "rev-parse", "HEAD").strip()
    # The check needs the grading file in both copies, and the run must not see it.
    made(f"ls > {seen}/during; {action}", "sh grade.sh", graded=graded)

    done = start_eval()

    assert verdict(done)[1] == expected
    assert "grade.sh" not in (seen / "during").read_text()
    assert (seen / "checks").read_text().count("ran") == 2


def test_what_a_run_leaves_in_git_is_gone_before_the_checks(replay):
    made, start_eval, _ = replay
    made(
        "echo x > done.txt; echo x > .git/planted",
        "test ! -e .git/planted && test -f done.txt",
    )

    assert verdict(start_eval())[1] == "passed"


def test_the_checks_get_no_variable_the_person_exported(replay, monkeypatch):
    made, start_eval, _ = replay
    made("echo x > done.txt", 'test -z "$API_TOKEN" && test -f done.txt')
    monkeypatch.setenv("API_TOKEN", "secret")

    assert verdict(start_eval())[1] == "passed"


def test_spend_past_the_ceiling_is_said_and_nothing_more_is_started(replay):
    made, start_eval, _ = replay
    made("echo x > done.txt", cost=20)

    done = start_eval("--runs", "2")

    assert [line.split("\t")[1] for line in done.stdout.splitlines()] == [
        "passed",
        "not run",
    ]
    assert "more than the $15.00 ceiling" in done.stderr


def test_settings_that_widen_a_run_refuse_it(replay, repository):
    made, start_eval, seen = replay
    made("echo x > done.txt")
    commit_files(
        repository,
        {".claude/settings.json": '{"permissions": {"allow": ["Bash(*)"]}}'},
        "allow all",
    )

    done = start_eval()

    assert ("permissions.allow" in done.stdout, (seen / "args").exists()) == (
        True,
        False,
    )


def test_a_case_its_grading_files_pass_untouched_is_refused(replay, repository):
    made, start_eval, seen = replay
    commit_files(repository, {"grade.sh": "true\n"}, "grading that judges nothing")
    graded = git(repository, "rev-parse", "HEAD").strip()
    made("echo x > done.txt", "sh grade.sh", graded=graded)

    done = start_eval()

    assert (verdict(done)[1], (seen / "args").exists()) == ("refused", False)


def test_each_run_is_recorded_and_shown_and_measured(replay, repository):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    start_eval()

    record = repository / ".asdlc" / "eval-results.jsonl"
    [held] = [json.loads(line) for line in record.read_text().splitlines()]
    given = ["--root", str(repository)]
    shown = CliRunner().invoke(cli, ["eval", "show", *given])
    measured = CliRunner().invoke(cli, ["measure", "show", "eval-pass-rate", *given])

    assert (held["case"], held["verdict"], held["cost"]) == ("a", "passed", 0.5)
    assert (held["model"], held["why"]) == ("m-1", "")
    assert held["at"] >= int(held["suite"]) > 1_700_000_000
    assert shown.stdout.split("\t")[1:4] == ["100%", "1/1", "$0.50"]
    assert measured.stdout.startswith("a\t100%\t")


def test_measure_counts_the_runs_a_refused_case_skipped(replay, repository):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    cases = repository / ".asdlc" / "evals"
    start = git(repository, "rev-parse", "HEAD").strip()
    (cases / "b.toml").write_text(
        f'from = "{start}"\nprompt = "Do it"\nchecks = ["true"]\n'
        'may_change = ["done.txt"]\n'
    )

    start_eval("--runs", "3")

    def output(*command: str) -> list[list[str]]:
        given = ["--root", str(repository)]
        done = CliRunner().invoke(cli, [*command, *given])
        return [line.split("\t") for line in done.stdout.splitlines()]

    [suite] = output("eval", "show")
    assert {"50%", "3/6"} <= set(suite)
    [rate] = [f for f in output("measure", "list") if f[0] == "eval-pass-rate"]
    assert {"50%", "6"} <= set(rate)
    shown = output("measure", "show", "eval-pass-rate")
    assert [f[1] for f in shown if f[0] == "not recorded"] == ["0%", "0%"]


def test_measure_is_over_the_latest_run_and_shows_every_one(replay, repository):
    made, start_eval, _ = replay
    made("true")
    start_eval()
    made("echo x > done.txt")
    start_eval()
    given = ["--root", str(repository)]

    listed = CliRunner().invoke(cli, ["measure", "list", *given])
    shown = CliRunner().invoke(cli, ["measure", "show", "eval-pass-rate", *given])

    rows = [line.split("\t") for line in listed.stdout.splitlines()]
    [rate] = [fields for fields in rows if fields[0] == "eval-pass-rate"]
    assert rate[3:5] == ["100%", "1"]
    assert [line.split("\t")[1] for line in shown.stdout.splitlines()] == ["0%", "100%"]


@pytest.mark.parametrize(("ignored", "warned"), [(False, True), (True, False)])
def test_a_record_git_would_not_ignore_is_warned_about(
    replay, repository, ignored, warned
):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    if ignored:
        (repository / ".git" / "info" / "exclude").write_text(".asdlc/*.jsonl\n")

    done = start_eval()

    assert ("does not ignore" in done.stderr) == warned


def test_why_a_run_failed_is_recorded(replay, repository):
    made, start_eval, _ = replay
    made("true")

    start_eval()

    record = repository / ".asdlc" / "eval-results.jsonl"
    assert "exited 1" in json.loads(record.read_text())["why"]


def recorded_plugin(repository) -> str:
    record = repository / ".asdlc" / "eval-results.jsonl"
    return json.loads(record.read_text())["plugin"]


def test_a_plugin_outside_a_checkout_is_recorded_by_its_folders_name(
    replay, repository
):
    made, start_eval, seen = replay
    made("echo x > done.txt")

    start_eval()

    assert recorded_plugin(repository) == seen.name


def test_a_plugin_in_a_checkout_is_recorded_by_the_checkouts_head(replay, repository):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    checkout = {"pyproject.toml": "", "src/asdlc/__init__.py": ""}
    commit_files(repository, checkout, "make a checkout")
    plugin = repository / "plugins" / "asdlc"
    plugin.mkdir(parents=True)

    start_eval("--plugin-dir", str(plugin))

    assert recorded_plugin(repository) == git(repository, "rev-parse", "HEAD").strip()


def test_a_failed_run_is_printed_with_its_reason(replay, capsys):
    made, start_eval, _ = replay
    made("true")

    done = start_eval()
    printed = capsys.readouterr().out

    assert "exited 1" in done.stdout
    assert done.stdout in printed
    assert done.stderr and done.stderr in printed
    assert "Traceback" not in printed


def test_a_crash_is_printed_with_its_traceback(replay, monkeypatch, capsys):
    made, start_eval, _ = replay
    made("echo x > done.txt")

    def crash(*_):
        raise RuntimeError("the replay broke")

    monkeypatch.setattr("asdlc.cli._replay", crash)

    done = start_eval()
    printed = capsys.readouterr().out

    assert done.stdout in printed
    assert done.stderr in printed
    for part in ("Traceback", "RuntimeError", "the replay broke"):
        assert part in printed


# `CliRunner` does not go through `main`, so these run the command as a process.
# A test runner can be started with a signal ignored, which the child would keep.
AS_A_PROCESS = """
import signal
from asdlc.cli import main

signal.signal(signal.SIGINT, signal.default_int_handler)
signal.signal(signal.SIGTERM, signal.SIG_DFL)
signal.signal(signal.SIGHUP, signal.SIG_DFL)
main()
"""
SIGNALS = [signal.SIGINT, signal.SIGTERM, signal.SIGHUP]


def running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def waited(done, seconds: float = 120) -> bool:
    until = time.monotonic() + seconds
    while not done():
        if time.monotonic() > until:
            return False
        time.sleep(0.02)
    return True


@pytest.fixture
def sleeping(replay, repository, apart):
    """Start `eval start --runs 2`, and wait for its `claude` to be asleep."""
    made, _, seen = replay
    pids, commands = seen / "pids", []
    made(
        f"{starts_apart(apart)}\n"
        f"sleep 600 &\necho $$ $! $(cat '{apart}') > {pids}.part; "
        f"echo ran >> {seen}/started; mv {pids}.part {pids}; wait"
    )

    def stood_in() -> list[int]:
        return [int(pid) for pid in pids.read_text().split()] if pids.exists() else []

    def begin(**how) -> subprocess.Popen:
        given = ["eval", "start", "--root", str(repository), "--runs", "2"]
        command = subprocess.Popen(
            [sys.executable, "-c", AS_A_PROCESS, *given, "--plugin-dir", str(seen)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            **how,
        )
        commands.append(command)
        assert waited(lambda: pids.exists() or command.poll() is not None)
        assert pids.exists(), command.communicate()
        return command

    yield begin, stood_in, seen
    for command in commands:
        command.kill()
        command.wait()
    for pid in stood_in():
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)


@pytest.mark.parametrize("number", SIGNALS)
def test_a_signal_ends_eval_start_with_130_and_nothing_left_running(sleeping, number):
    begin, stood_in, seen = sleeping
    command = begin()

    command.send_signal(number)
    printed = command.communicate(timeout=120)

    assert command.returncode == 130, printed
    assert waited(lambda: not any(map(running, stood_in())))
    assert (seen / "started").read_text() == "ran\n"


def test_a_signal_ends_eval_start_with_130_when_stderr_has_no_reader(sleeping):
    begin, _, _ = sleeping
    command = begin()
    command.stderr.close()

    command.send_signal(signal.SIGHUP)
    command.stdout.read()

    assert command.wait(timeout=120) == 130


@pytest.mark.parametrize("descriptor", [1, 2], ids=["stdout", "stderr"])
def test_a_signal_ends_eval_start_with_130_when_a_stream_is_closed(
    sleeping, descriptor
):
    begin, _, _ = sleeping
    # Closed in the child before Python starts, as `>&-` does, so the stream is None.
    command = begin(preexec_fn=functools.partial(os.close, descriptor))

    command.send_signal(signal.SIGINT)
    printed = command.communicate(timeout=120)

    assert command.returncode == 130, printed


@pytest.mark.parametrize(
    ("damaged", "checked", "ran"),
    [(1, 0, False), (2, 1, False), (3, 1, True)],
    ids=["untouched", "run in", "restored"],
)
def test_a_copy_that_lacks_part_of_the_history_ends_the_command(
    replay, monkeypatch, damaged, checked, ran
):
    made, start_eval, seen = replay
    made("echo x > done.txt")
    real, copied, depth = shutil.copytree, [], []

    def copytree(source, target, *args, **kwargs):
        # `copytree` calls itself by name for each folder: count the outer calls.
        depth.append(target)
        try:
            done = real(source, target, *args, **kwargs)
        finally:
            depth.pop()
        if not depth:
            copied.append(target)
            if len(copied) == damaged:
                # A whole copy holds `.git`; a restored `.git` is the target.
                top = Path(target)
                held = top / ".git" if (top / ".git").is_dir() else top
                (held / "refs" / "heads" / "main").unlink()
        return done

    monkeypatch.setattr(shutil, "copytree", copytree)

    done = start_eval()

    assert (done.exit_code, done.stdout) == (1, "")
    assert "lacks part of its history" in done.stderr
    checks = seen / "checks"
    assert (checks.read_text().count("ran") if checks.exists() else 0) == checked
    assert (seen / "args").exists() == ran
    assert len(copied) == damaged


def held_lines(repository) -> list[tuple]:
    record = repository / ".asdlc" / "eval-results.jsonl"
    if not record.exists():
        return []
    lines = map(json.loads, record.read_text().splitlines())
    return [(o["verdict"], o["why"], o["cost"], o["model"]) for o in lines]


# The stand-in's own result is not reached: it is still asleep when interrupted.
SLEEP = "touch {seen}/asleep; sleep 600"
PRINTED = json.dumps(RESULT | {"total_cost_usd": 0.25})
AT_THE_LIMIT = ("failed", "interrupted", run_limit(0.0), "m-1")


@pytest.mark.parametrize(
    ("action", "check", "expected"),
    [
        (SLEEP, "test -f done.txt", [AT_THE_LIMIT]),
        (
            f"echo '{PRINTED}'; {SLEEP}",
            "test -f done.txt",
            [("failed", "interrupted", 0.25, "m-1")],
        ),
        (
            "echo x > done.txt",
            f"test -f done.txt || exit 1; {SLEEP}",
            [("failed", "interrupted", 0.5, "m-1")],
        ),
        ("echo x > done.txt", SLEEP, []),
    ],
    ids=["running", "cost printed", "checking the run", "checking untouched"],
)
def test_an_interrupted_run_is_recorded_once_its_program_has_started(
    replay, repository, action, check, expected
):
    made, _, seen = replay
    made(action.replace("{seen}", str(seen)), check.replace("{seen}", str(seen)))
    given = ["eval", "start", "--root", str(repository), "--runs", "2"]
    command = subprocess.Popen(
        [sys.executable, "-c", AS_A_PROCESS, *given, "--plugin-dir", str(seen)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert waited(lambda: (seen / "asleep").exists() or command.poll() is not None)
        assert (seen / "asleep").exists(), command.communicate()

        command.send_signal(signal.SIGTERM)
        printed = command.communicate(timeout=120)
    finally:
        command.kill()
        command.wait()

    assert command.returncode == 130, printed
    assert held_lines(repository) == expected


def test_a_signal_as_the_line_is_written_does_not_write_it_twice(
    replay, repository, monkeypatch
):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    append_line = evals.append_line

    def then_a_signal(path, line):
        append_line(path, line)
        os.kill(os.getpid(), signal.SIGINT)

    monkeypatch.setattr(evals, "append_line", then_a_signal)
    before = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        done = start_eval("--runs", "2")
    finally:
        signal.signal(signal.SIGINT, before)

    assert done.exit_code != 0
    assert held_lines(repository) == [("passed", "", 0.5, "m-1")]


# As `AS_A_PROCESS`, and says which folders the command made. Tests run in
# parallel, so `/tmp` holds other commands' folders too.
TELLING_ITS_FOLDERS = AS_A_PROCESS.replace(
    "main()\n",
    """
import sys
from asdlc.io import evals

new_folder, said = evals.new_folder, sys.argv.pop(1)

def telling():
    folder = new_folder()
    with open(said, "a") as out:
        print(folder, file=out)
    return folder

evals.new_folder = telling
main()
""",
)
NOTE = json.dumps({"type": "note"})


@pytest.fixture
def interrupted(replay, repository):
    """Interrupt `eval start` while its `claude` sleeps; give what is left."""
    made, _, seen = replay
    folders: list[Path] = []

    def interrupt(*args: str, first: str = "true", reader: bool = True):
        made(
            f"pwd > {seen}/ran; echo '{NOTE}'; {first}; touch {seen}/asleep; sleep 600"
        )
        said = seen / "folders"
        given = ["eval", "start", "--root", str(repository), "--plugin-dir", str(seen)]
        command = subprocess.Popen(
            [sys.executable, "-c", TELLING_ITS_FOLDERS, str(said), *given, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert waited(
                lambda: (seen / "asleep").exists() or command.poll() is not None
            )
            assert (seen / "asleep").exists(), command.communicate()
            folders.extend(map(Path, said.read_text().splitlines()))
            if not reader:
                command.stderr.close()
            command.send_signal(signal.SIGHUP)
            out = command.stdout.read()
            err = command.stderr.read() if reader else ""
            command.wait(timeout=120)
        finally:
            command.kill()
            command.wait()
        assert command.returncode == 130, (out, err)
        ran = Path((seen / "ran").read_text().strip())
        assert len(folders) == 3 and ran in folders
        return folders, ran, err

    yield interrupt
    for folder in folders:
        evals.remove_folder(folder)
        output = Path(f"{folder}.jsonl")
        if output.is_dir():
            output.rmdir()
        else:
            output.unlink(missing_ok=True)


@pytest.mark.parametrize("reader", [True, False], ids=["read", "stderr gone"])
def test_an_interrupted_run_leaves_none_of_its_copies(interrupted, repository, reader):
    folders, _, _ = interrupted(reader=reader)

    assert [folder for folder in folders if folder.exists()] == []
    assert len(held_lines(repository)) == 1


def test_an_interrupted_run_keeps_its_copies_and_output_where_it_says(interrupted):
    folders, ran, err = interrupted("--keep")

    assert all(folder.is_dir() and str(folder) in err for folder in folders)
    assert f"its output {ran}.jsonl" in err
    output = Path(f"{ran}.jsonl").read_text().splitlines()
    assert [json.loads(line)["type"] for line in output] == ["system", "note"]


@pytest.mark.parametrize(
    ("first", "reader"),
    [("true", False), ('mkdir "$PWD.jsonl"', True)],
    ids=["stderr gone", "output cannot be written"],
)
def test_what_cannot_be_written_does_not_take_the_place_of_the_interrupt(
    interrupted, repository, first, reader
):
    folders, _, _ = interrupted("--keep", first=first, reader=reader)

    assert all(folder.is_dir() for folder in folders)
    assert [line[:2] for line in held_lines(repository)] == [("failed", "interrupted")]


@pytest.mark.parametrize(
    ("name", "call", "lines", "flags"),
    [
        ("new_folder", 2, 0, []),
        ("new_folder", 3, 0, ["--keep"]),
        ("remove_folder", 1, 1, []),
    ],
    ids=["as the folders are made", "as the last is made", "as they are removed"],
)
def test_a_signal_between_two_folders_leaves_none_of_them(
    replay, repository, monkeypatch, name, call, lines, flags
):
    made, start_eval, _ = replay
    made("echo x > done.txt")
    new_folder, real = evals.new_folder, getattr(evals, name)
    folders, calls = [], []

    def noted():
        folders.append(new_folder())
        return folders[-1]

    monkeypatch.setattr(evals, "new_folder", noted)
    wrapped = noted if name == "new_folder" else real

    def with_a_signal(*args):
        done = wrapped(*args)
        calls.append(args)
        if len(calls) == call:
            os.kill(os.getpid(), signal.SIGINT)
        return done

    monkeypatch.setattr(evals, name, with_a_signal)
    before = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        done = start_eval(*flags)
    finally:
        signal.signal(signal.SIGINT, before)

    # Aborted as the signal has it, and not by an error of the cleanup.
    assert isinstance(done.exception, SystemExit)
    assert folders and [folder for folder in folders if folder.exists()] == []
    assert len(held_lines(repository)) == lines
