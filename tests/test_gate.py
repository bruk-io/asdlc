"""`run-gate`: what stands between Claude and main when asdlc cannot answer."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from tests.conftest import ROOT

GATE = ROOT / "plugins" / "asdlc" / "scripts" / "run-gate"


def run_gate(
    command: str, cwd: Path, data: Path, hook: str = "merge"
) -> subprocess.CompletedProcess[str]:
    call = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    return subprocess.run(
        [str(GATE), hook],
        input=json.dumps(call),
        env={"PATH": "/usr/bin:/bin", "CLAUDE_PLUGIN_DATA": str(data)},
        capture_output=True,
        text=True,
    )


def install(data: Path, script: str) -> None:
    asdlc = data / "asdlc" / "venv" / "bin" / "asdlc"
    asdlc.parent.mkdir(parents=True)
    asdlc.write_text(f"#!/bin/sh\n{script}\n")
    asdlc.chmod(0o755)


@pytest.mark.parametrize("installed", [None, "exit 1"], ids=["missing", "failing"])
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push"])
def test_a_merge_or_push_is_refused_when_asdlc_cannot_judge_it(
    repository, tmp_path_factory, installed, command
):
    data = tmp_path_factory.mktemp("data")
    if installed:
        install(data, installed)

    done = run_gate(command, repository, data)

    assert done.returncode == 2
    assert "refused" in done.stderr


def test_another_command_is_let_through_so_the_install_can_be_repaired(
    repository, tmp_path_factory
):
    done = run_gate("which uv", repository, tmp_path_factory.mktemp("data"))

    assert done.returncode == 0
    assert "not checked" in json.loads(done.stdout)["systemMessage"]


def test_a_repository_that_does_not_use_asdlc_is_left_alone(tmp_path):
    assert run_gate("git push", tmp_path, tmp_path / "data").returncode == 0


def test_what_asdlc_answers_is_passed_on(repository, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    install(data, 'cat >/dev/null; echo "$@"')

    done = run_gate("git push", repository, data)

    assert (done.returncode, done.stdout) == (0, "hook run merge\n")


def hooks_before_bash() -> list[dict]:
    registered = json.loads((GATE.parents[1] / "hooks" / "hooks.json").read_text())
    entries = registered["hooks"]["PreToolUse"]
    return [hook for entry in entries for hook in entry["hooks"]]


def test_every_hook_before_a_tool_goes_through_the_gate_and_blocks_on_failure():
    for hook in hooks_before_bash():
        assert hook["command"].startswith('"${CLAUDE_PLUGIN_ROOT}/scripts/run-gate" ')
        assert hook["onFailure"] == "block"


def test_the_hooks_module_stands_above_no_hook_that_judges_a_tool():
    """A hooks module runs above the plugin's command hooks, so one that hooked a
    tool call could answer in place of the guard or the merge gate."""
    hooks = GATE.parents[1] / "hooks"
    [module] = json.loads((hooks / "hooks.json").read_text())["modules"]
    sources = [p for p in hooks.glob("*.ts*") if ".test." not in p.name]
    events = [
        event
        for source in sources
        for event in re.findall(r"\bon\(\s*'([^']+)'", source.read_text())
    ]

    assert hooks / module in sources
    assert set(events) == {"session.start", "command.run", "turn.complete", "ui.render"}


def test_a_push_is_refused_when_the_guard_has_no_asdlc(repository, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")

    assert run_gate("git push", repository, data, "guard").returncode == 2
