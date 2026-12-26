"""`run-gate`: what stands between Claude and main when asdlc cannot answer.

And `command`, the script that chooses which asdlc it and the other hooks call.
"""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.conftest import ROOT

PLUGIN = ROOT / "plugins" / "asdlc"
GATE = PLUGIN / "scripts" / "run-gate"
CHOOSE = PLUGIN / "scripts" / "command"


def run_gate(
    command: str, cwd: Path, data: Path, hook: str = "merge"
) -> subprocess.CompletedProcess[str]:
    call = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    return subprocess.run(
        [str(GATE), hook],
        input=json.dumps(call),
        env=environment(data),
        capture_output=True,
        text=True,
    )


def environment(data: Path, plugin: Path = PLUGIN) -> dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin",
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "CLAUDE_PLUGIN_DATA": str(data),
    }


def install(data: Path, script: str, folder: Path | None = None) -> Path:
    """Put a command in `folder`, which is `asdlc/` under `data` by default."""
    asdlc = (folder or data / "asdlc") / "venv" / "bin" / "asdlc"
    asdlc.parent.mkdir(parents=True)
    asdlc.write_text(f"#!/bin/sh\n{script}\n")
    asdlc.chmod(0o755)
    python = asdlc.parent / "python"
    python.write_text("#!/bin/sh\n")
    python.chmod(0o755)
    return asdlc


def lose_python(asdlc: Path) -> None:
    """Leave the command where it is, with a Python that is not there."""
    python = asdlc.parent / "python"
    python.unlink()
    python.symlink_to(asdlc.parent / "removed")


def install_marked(data: Path, name: str, when: int, script: str = "") -> Path:
    """Put a command under `by/`, marked as installed at `when`."""
    folder = data / "asdlc" / "by" / name
    asdlc = install(data, script, folder)
    (folder / "installed").touch()
    os.utime(folder / "installed", (when, when))
    return asdlc


def choose(data: Path, *args: str, plugin: Path = PLUGIN) -> str:
    done = subprocess.run(
        [str(CHOOSE), *args],
        env=environment(data, plugin),
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.removesuffix("\n")


def own_folder(data: Path) -> Path:
    return Path(choose(data, "folder"))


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


def test_the_guard_has_one_handler_before_bash_and_it_has_no_filter():
    registered = json.loads((GATE.parents[1] / "hooks" / "hooks.json").read_text())
    guards = [
        (entry["matcher"], hook)
        for entry in registered["hooks"]["PreToolUse"]
        for hook in entry["hooks"]
        if hook["command"].endswith('/run-gate" guard')
    ]

    [(matcher, hook)] = guards
    assert matcher == "Bash"
    assert "if" not in hook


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


def test_a_folders_place_is_named_for_the_folder_and_a_sum_of_its_path(tmp_path):
    plugin = tmp_path / "one" / "0123456789ab"
    namesake = tmp_path / "two" / "0123456789ab"
    summed = subprocess.run(
        ["cksum"], input=str(plugin), capture_output=True, text=True, check=True
    )

    folder = choose(tmp_path, "folder", plugin=plugin)

    name = f"0123456789ab-{summed.stdout.split()[0]}"
    assert folder == str(tmp_path / "asdlc" / "by" / name)
    assert choose(tmp_path, "folder", plugin=namesake) != folder


def test_the_folders_own_command_is_chosen_over_a_newer_other_one(tmp_path):
    own = install(tmp_path, "", own_folder(tmp_path))
    (own_folder(tmp_path) / "installed").touch()
    os.utime(own_folder(tmp_path) / "installed", (1_000, 1_000))
    install_marked(tmp_path, "other", 2_000)
    install(tmp_path, "")

    assert choose(tmp_path) == str(own)


def test_without_one_of_its_own_the_newest_marked_command_is_chosen(tmp_path):
    install_marked(tmp_path, "a", 1_000)
    newest = install_marked(tmp_path, "b", 3_000)
    install_marked(tmp_path, "c", 2_000)
    install(tmp_path, "", tmp_path / "asdlc" / "by" / "unmarked")
    install(tmp_path, "")

    assert choose(tmp_path) == str(newest)


def test_a_command_whose_python_has_gone_is_passed_over(tmp_path):
    own = install(tmp_path, "", own_folder(tmp_path))
    good = install_marked(tmp_path, "a", 1_000)
    newest = install_marked(tmp_path, "b", 3_000)
    lose_python(own)
    lose_python(newest)

    assert choose(tmp_path) == str(good)


def test_with_none_marked_the_command_in_asdlc_venv_is_chosen(tmp_path):
    old = install(tmp_path, "")
    install(tmp_path, "", tmp_path / "asdlc" / "by" / "unmarked")

    assert choose(tmp_path) == str(old)


def hooks_that_call_the_command() -> dict[str, str]:
    """Return each hook in hooks.json that runs asdlc itself, by what it runs."""
    registered = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    return {
        f"{event} {hook['command'].rsplit(' ', 1)[-1]}": hook["command"]
        for event, entries in registered["hooks"].items()
        for entry in entries
        for hook in entry["hooks"]
        if "hook run" in hook["command"]
    }


HOOKS = hooks_that_call_the_command()


def run_hook(command: str, data: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["/bin/sh", "-c", command],
        input="{}",
        env=environment(data),
        capture_output=True,
        text=True,
    )


def test_the_hooks_that_run_asdlc_themselves_are_lint_grant_and_revoke():
    assert sorted(HOOKS) == [
        "PostToolUse lint",
        "SessionEnd revoke",
        "UserPromptExpansion grant",
    ]


@pytest.mark.parametrize("name", HOOKS)
def test_a_hook_calls_the_command_that_is_chosen(tmp_path, name):
    install_marked(tmp_path, "other", 1_000, 'echo "$@"')
    install(tmp_path, "echo old")

    done = run_hook(HOOKS[name], tmp_path)

    assert (done.returncode, done.stdout) == (0, f"hook run {name.split()[1]}\n")


@pytest.mark.parametrize("name", HOOKS)
def test_with_no_command_a_hook_says_it_was_not_installed(tmp_path, name):
    done = run_hook(HOOKS[name], tmp_path)

    assert done.returncode == 1
    assert "the command was not installed" in done.stderr


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_the_gate_calls_the_command_that_is_chosen(repository, tmp_path, hook):
    install_marked(tmp_path, "other", 1_000, 'cat >/dev/null; echo "$@"')
    install(tmp_path, "exit 1")

    done = run_gate("git push", repository, tmp_path, hook)

    assert (done.returncode, done.stdout) == (0, f"hook run {hook}\n")
