"""`asdlc eval start`, on a real repository with a stand-in for `claude`."""

import json

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from tests.conftest import commit_files, git

INIT = {"type": "system", "subtype": "init", "mcp_servers": [], "tools": ["Bash"]}
RESULT = {"type": "result", "total_cost_usd": 0.5, "is_error": False}


@pytest.fixture
def replay(repository, tmp_path_factory):
    """Set up a case that wants `done.txt`, and a `claude` that does `action`."""
    # Outside the repository, so what the stand-in records is not in its checkout.
    seen = tmp_path_factory.mktemp("seen")
    commit_files(repository, {".gitignore": "build/\n"}, "ignore build")
    start = git(repository, "rev-parse", "HEAD").strip()
    program = seen / "claude"
    git(repository, "config", "asdlc.claude", str(program))

    def made(action: str, check: str = "test -f done.txt", mode: str = "default"):
        check = f"echo ran >> {seen}/checks; {check}"
        cases = repository / ".asdlc" / "evals"
        cases.mkdir(parents=True, exist_ok=True)
        (cases / "a.toml").write_text(
            f'from = "{start}"\nprompt = "Do it"\nchecks = [{json.dumps(check)}]\n'
            'may_change = ["done.txt"]\n'
        )
        program.write_text(
            "#!/bin/sh\n"
            f"env | cut -d= -f1 > {seen}/env\n"
            f"printf '%s\\n' \"$@\" > {seen}/args\n"
            f"echo '{json.dumps(INIT | {'permissionMode': mode})}'\n"
            f"{action}\n"
            f"echo '{json.dumps(RESULT)}'\n"
        )
        program.chmod(0o755)

    def start_eval(*args: str):
        given = ["eval", "start", "--root", str(repository)]
        return CliRunner().invoke(cli, [*given, "--plugin-dir", str(seen), *args])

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
        "echo x > done.txt; mkdir build; echo x > build/steer",
        "test -f done.txt && test ! -e build/steer",
    )

    assert verdict(start_eval())[1] == "passed"


def test_a_case_whose_checks_pass_untouched_is_refused_and_nothing_is_run(replay):
    made, start_eval, seen = replay
    made("true", "true")

    done = start_eval("--runs", "3")

    assert (done.exit_code, done.stdout.count("refused")) == (1, 1)
    assert not (seen / "args").exists()


def test_a_run_that_is_not_isolated_is_stopped_and_fails(replay):
    made, start_eval, _ = replay
    made("sleep 20; echo x > done.txt", mode="acceptEdits")

    done = start_eval()

    assert (verdict(done)[1], "permission mode" in done.stdout) == ("failed", True)


def test_no_run_starts_that_could_pass_the_ceiling(replay):
    made, start_eval, _ = replay
    made("echo x > done.txt")

    done = start_eval("--runs", "2", "--max-cost-usd", "1.6", "--threshold", "0.5")

    assert done.exit_code == 0
    assert [line.split("\t")[1] for line in done.stdout.splitlines()] == [
        "passed",
        "not run",
    ]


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
