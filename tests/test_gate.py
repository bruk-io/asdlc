"""`run-gate`: what stands between Claude and main when asdlc cannot answer.

And `command`, the script that chooses which asdlc it and the other hooks call.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import GH_STAND_IN, ROOT, calls, commit_files, git

PLUGIN = ROOT / "plugins" / "asdlc"
GATE = PLUGIN / "scripts" / "run-gate"
CHOOSE = PLUGIN / "scripts" / "command"

ASDLC_MERGE = "asdlc branch set spec/a --merged --commit c1"


def run_gate(
    command: str, cwd: Path, data: Path, hook: str = "merge"
) -> subprocess.CompletedProcess[str]:
    call = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    return run_gate_on(json.dumps(call), data, hook)


def run_gate_on(
    given: str, data: Path, hook: str = "merge"
) -> subprocess.CompletedProcess[str]:
    """Run the gate on any input, with no command unless one is in `data`."""
    return subprocess.run(
        [str(GATE), hook],
        input=given,
        env=environment(data),
        capture_output=True,
        text=True,
    )


def run_gate_within(
    given: str, data: Path, hook: str, cwd: Path, seconds: float = 10
) -> tuple[int, str]:
    """Run the gate with a time limit, and give its status and stderr.

    The gate gets a process group of its own, all of which is killed when the
    time is up: a program it started would otherwise go on running.

    Raises:
        subprocess.TimeoutExpired: when the time is up.
    """
    gate = subprocess.Popen(
        [str(GATE), hook],
        cwd=cwd,
        env=environment(data),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        _, said = gate.communicate(given, timeout=seconds)
    except subprocess.TimeoutExpired:
        os.killpg(gate.pid, signal.SIGKILL)
        gate.communicate()
        raise
    return gate.returncode, said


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
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push", ASDLC_MERGE])
def test_a_merge_or_push_is_refused_when_asdlc_cannot_judge_it(
    repository, tmp_path_factory, installed, command
):
    data = tmp_path_factory.mktemp("data")
    if installed:
        install(data, installed)

    done = run_gate(command, repository, data)

    assert done.returncode == 2
    assert "refused" in done.stderr


def test_a_merge_by_asdlc_is_refused_without_a_grant(repository, tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    real = Path(sys.executable).parent / "asdlc"
    install(data, f'exec "{real}" "$@"', own_folder(data))
    (own_folder(data) / "installed").touch()

    done = run_gate(ASDLC_MERGE, repository, data)
    answer = json.loads(done.stdout)["hookSpecificOutput"]

    assert answer["permissionDecision"] == "deny"
    assert "/asdlc:allow-merge" in answer["permissionDecisionReason"]
    assert run_gate("asdlc branch list", repository, data).stdout == ""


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
    install(data, 'cat >/dev/null; echo "$@"', own_folder(data))
    (own_folder(data) / "installed").touch()

    done = run_gate("git push", repository, data)

    assert (done.returncode, done.stdout) == (0, "hook run merge\n")


def bash_call(line: str, cwd: Path, **others: object) -> dict:
    return {
        "cwd": str(cwd),
        "tool_name": "Bash",
        "tool_input": {"command": line},
        **others,
    }


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_words_outside_the_command_refuse_nothing(repository, tmp_path, hook):
    repository = shutil.copytree(repository, tmp_path / "merge-push")
    call = bash_call(
        "ls",
        repository,
        transcript_path="/x/merge-push/t.jsonl",
        tool_input={
            "description": 'merge, push, "command": "git push"',
            "command": "ls",
        },
    )

    done = run_gate_on(json.dumps(call), tmp_path / "data", hook)

    assert done.returncode == 0
    assert "not checked" in json.loads(done.stdout)["systemMessage"]
    # The same repository does refuse a push.
    assert run_gate("git push", repository, tmp_path / "data", hook).returncode == 2


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    "command",
    [
        "gh pr merge 5",
        "git push",
        "gh api repos/o/r/git/refs/heads/main",
        "gh api graphql -f query='mutation { enablePullRequestAutoMerge }'",
        'echo "a" && git push',
        'echo "a\\" && git push',
        "ls\n\tgit push",
        "x" * 100_000 + ' "{[" git push',
    ],
    ids=["merge", "push", "refs", "auto-merge", "quote", "backslash", "lines", "long"],
)
def test_a_command_that_mentions_a_merge_or_push_is_refused(
    repository, tmp_path_factory, hook, command
):
    done = run_gate(command, repository, tmp_path_factory.mktemp("data"), hook)

    assert done.returncode == 2


def test_git_refs_is_found_when_its_slash_is_escaped(repository, tmp_path_factory):
    call = bash_call("gh api repos/o/r/git/refs/heads/main", repository)
    given = json.dumps(call).replace("git/refs", "git\\/refs")
    assert "git\\/refs" in given

    done = run_gate_on(given, tmp_path_factory.mktemp("data"))

    assert done.returncode == 2


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_the_words_are_matched_in_their_own_letter_case(
    repository, tmp_path_factory, hook
):
    data = tmp_path_factory.mktemp("data")

    done = run_gate("cat .git/MERGE_HEAD", repository, data, hook)

    assert done.returncode == 0


@pytest.mark.parametrize("indent", [None, 2], ids=["one-line", "many-lines"])
def test_only_the_tool_inputs_own_command_is_read(repository, tmp_path_factory, indent):
    call = bash_call(
        "ls",
        repository,
        command="git push",
        other={"tool_name": "merge", "tool_input": {"command": "git push"}},
        tool_input={
            "nested": {"command": "git push"},
            "list": [{"command": "git push"}, "]}", 1],
            "command": "ls",
        },
    )

    done = run_gate_on(json.dumps(call, indent=indent), tmp_path_factory.mktemp("data"))

    assert done.returncode == 0


def test_an_empty_command_is_read(repository, tmp_path_factory):
    call = bash_call("", repository, transcript_path="/x/merge/t.jsonl")

    done = run_gate_on(json.dumps(call), tmp_path_factory.mktemp("data"))

    assert done.returncode == 0


@pytest.mark.parametrize(
    "tool",
    [
        "mcp__github__merge_pull_request",
        "mcp__github__enable_pr_auto_merge",
        "mcp__github__enable_pull_request_automerge",
    ],
)
def test_a_tool_that_merges_is_refused_for_its_name(repository, tmp_path_factory, tool):
    call = {"cwd": str(repository), "tool_name": tool, "tool_input": {"number": 5}}

    done = run_gate_on(json.dumps(call), tmp_path_factory.mktemp("data"))

    assert done.returncode == 2


def cut_off(call: dict) -> str:
    return json.dumps(call)[:-3]


def without_tool_name(call: dict) -> str:
    return json.dumps({key: call[key] for key in call if key != "tool_name"})


def without_command(call: dict) -> str:
    return json.dumps({**call, "tool_input": {}})


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("unread", [cut_off, without_tool_name, without_command])
@pytest.mark.parametrize(("folder", "status"), [("merge", 2), ("notes", 0)])
def test_an_input_that_cannot_be_read_is_judged_whole(
    repository, tmp_path_factory, hook, unread, folder, status
):
    call = bash_call("ls", repository, transcript_path=f"/x/{folder}/t.jsonl")

    done = run_gate_on(unread(call), tmp_path_factory.mktemp("data"), hook)

    assert done.returncode == status


A_LISTING = '[{"name": "slug", "type": "dir"}]'
MERGE_TOOLS = [
    "mcp__github__merge_pull_request",
    "mcp__github__enable_pr_auto_merge",
    "mcp__github__enable_pull_request_automerge",
]


def below(root: Path) -> Path:
    """Make a folder two levels below `root` and return it."""
    folder = root / "below" / "deeper"
    folder.mkdir(parents=True)
    return folder


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push"])
def test_a_merge_or_push_from_a_subfolder_is_refused(repository, broken, hook, command):
    done = run_gate(command, below(repository), broken, hook)

    assert done.returncode == 2
    assert "refused" in done.stderr


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("tool", MERGE_TOOLS)
def test_a_tool_that_merges_is_refused_from_a_subfolder(repository, broken, hook, tool):
    folder = below(repository)
    call = {"cwd": str(folder), "tool_name": tool, "tool_input": {"number": 5}}

    done = run_gate_on(json.dumps(call), broken, hook)

    assert done.returncode == 2
    assert "refused" in done.stderr


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push"])
@pytest.mark.parametrize("folder", [".", "sub"], ids=["top", "subfolder"])
def test_an_intent_folder_below_the_top_does_not_make_a_repository_use_asdlc(
    tmp_path, broken, hook, command, folder
):
    root = tmp_path / "repository"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    commit_files(root, {"sub/intent/claims/intent.md": "a\n"}, "not at the top")

    done = run_gate(command, root / folder, broken, hook)

    assert (done.returncode, done.stderr) == (0, "")


def merge_call(cwd: Path, **arguments: object) -> str:
    given = {"owner": "o", "repo": "r", "pullNumber": 5, **arguments}
    tool = {"tool_name": MERGE_TOOLS[0], "tool_input": given, "cwd": str(cwd)}
    return json.dumps(tool)


@pytest.fixture
def elsewhere(tmp_path_factory, remote) -> Path:
    """A repository that does not use asdlc, naming the stand-in for gh."""
    folder = tmp_path_factory.mktemp("elsewhere")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "asdlc.gh", git(remote, "config", "asdlc.gh").strip())
    return folder


@pytest.mark.parametrize(
    ("intent", "said"),
    [(A_LISTING, "this merge or push was refused"), (None, "could not be looked up")],
    ids=["uses-asdlc", "cannot-be-looked-up"],
)
def test_a_tool_that_merges_is_judged_by_the_repository_it_names(
    gh, broken, elsewhere, intent, said
):
    if intent:
        gh.intent.write_text(intent)

    done = run_gate_on(merge_call(elsewhere), broken)

    assert done.returncode == 2
    assert said in done.stderr
    assert calls(gh)[0] == ["api", "repos/o/r/contents/intent?ref=main"]


def test_a_tool_that_merges_in_a_repository_without_asdlc_is_let_through(
    gh, broken, elsewhere
):
    gh.main.write_text('{"name": "main"}')

    done = run_gate_on(merge_call(elsewhere), broken)

    assert (done.returncode, done.stderr) == (0, "")
    assert len(calls(gh)) == 2


@pytest.mark.parametrize("name", [5, "a/b", "o\\u0077"], ids=["number", "two", "esc"])
def test_a_tool_that_merges_is_refused_for_a_name_that_cannot_be_asked_about(
    gh, broken, elsewhere, name
):
    done = run_gate_on(merge_call(elsewhere, owner=name), broken)

    assert done.returncode == 2
    assert calls(gh) == []


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    "command",
    ["git -C {repository} push origin main", "git -C '{repository}' push"],
)
def test_a_push_the_current_command_fails_on_is_judged_in_the_folder_git_names(
    repository, tmp_path_factory, hook, command
):
    outside = tmp_path_factory.mktemp("outside")
    data = tmp_path_factory.mktemp("data")
    install(data, "exit 1", own_folder(data))
    (own_folder(data) / "installed").touch()

    done = run_gate(command.format(repository=repository), outside, data, hook)

    assert done.returncode == 2
    assert "this merge or push was refused" in done.stderr


def test_a_command_that_pushes_nothing_is_not_judged_by_the_folder_git_names(
    repository, tmp_path_factory, broken
):
    outside = tmp_path_factory.mktemp("outside")

    done = run_gate(f"git -C {repository} merge x", outside, broken)

    assert done.returncode == 0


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

    done = run_gate("gh pr merge 5", repository, tmp_path, hook)

    assert (done.returncode, done.stdout) == (0, f"hook run {hook}\n")


WRITE_TOOLS = ["push_files", "create_or_update_file", "delete_file"]


def write_call(cwd: Path, tool: str = "push_files", **given: object) -> str:
    """Give a GitHub write as the hook gets it, with `given` over its arguments."""
    arguments = {"owner": "o", "repo": "r", "branch": "main", **given}
    return json.dumps(
        {"cwd": str(cwd), "tool_name": f"mcp__github__{tool}", "tool_input": arguments}
    )


@pytest.fixture(params=[None, "exit 1"], ids=["missing", "failing"])
def broken(request, tmp_path_factory) -> Path:
    """A plugin data folder whose asdlc is missing, or there and failing."""
    data = tmp_path_factory.mktemp("data")
    if request.param:
        install(data, request.param)
    return data


@pytest.mark.parametrize("tool", WRITE_TOOLS)
@pytest.mark.parametrize("branch", [{}, {"branch": "main"}], ids=["no-branch", "main"])
def test_a_write_to_main_is_refused_when_asdlc_cannot_judge_it(
    remote, gh, broken, tool, branch
):
    gh.intent.write_text(A_LISTING)
    call = json.loads(write_call(remote, tool))
    del call["tool_input"]["branch"]
    call["tool_input"].update(branch)

    done = run_gate_on(json.dumps(call), broken, "write")

    assert done.returncode == 2
    assert "the hook 'write' could not run" in done.stderr
    assert "Ask the person" in done.stderr
    assert "looked up" not in done.stderr
    assert calls(gh) == [["api", "repos/o/r/contents/intent?ref=main"]]


@pytest.mark.parametrize("tool", WRITE_TOOLS)
def test_a_write_to_another_branch_is_let_through(remote, gh, broken, tool):
    gh.intent.write_text(A_LISTING)

    done = run_gate_on(write_call(remote, tool, branch="other"), broken, "write")

    assert done.returncode == 0
    assert "not checked" in json.loads(done.stdout)["systemMessage"]
    assert calls(gh) == []


@pytest.mark.parametrize("intent", [None, '{"type": "file"}'], ids=["none", "file"])
def test_a_write_to_a_repository_without_asdlc_is_let_through(
    remote, gh, broken, intent
):
    gh.main.write_text('{"name": "main"}')
    if intent:
        gh.intent.write_text(intent)

    done = run_gate_on(write_call(remote), broken, "write")

    assert (done.returncode, done.stderr) == (0, "")


@pytest.mark.parametrize(
    ("intent", "fail"),
    [(None, None), ("[]", None), ("[", None), ("", None), (A_LISTING, "intent")],
    ids=["no-main", "empty", "cut-off", "nothing", "failed"],
)
def test_a_write_is_refused_when_the_repository_cannot_be_looked_up(
    remote, gh, broken, intent, fail
):
    if intent is not None:
        gh.intent.write_text(intent)
    if fail:
        gh.fail.write_text(fail)

    done = run_gate_on(write_call(remote), broken, "write")

    assert done.returncode == 2
    assert "could not be looked up" in done.stderr
    assert "Ask the person" in done.stderr


@pytest.mark.parametrize("name", ["owner", "repo"])
@pytest.mark.parametrize("value", ["", ".", "..", "a/b", "a b", "a?b", "\u00e9", 5])
def test_a_name_that_cannot_be_one_is_refused_and_not_asked_about(
    remote, gh, tmp_path_factory, name, value
):
    gh.main.write_text("{}")

    done = run_gate_on(
        write_call(remote, **{name: value}), tmp_path_factory.mktemp("data"), "write"
    )

    assert done.returncode == 2
    assert "could not be looked up" in done.stderr
    assert calls(gh) == []


@pytest.mark.parametrize("indent", [None, 2], ids=["one-line", "many-lines"])
def test_text_inside_another_value_is_not_read_as_an_argument(
    remote, gh, tmp_path_factory, indent
):
    gh.intent.write_text(A_LISTING)
    inner = {"owner": "x", "repo": "y", "branch": "other"}
    call = json.loads(write_call(remote))
    call["tool_input"] = {
        "content": '"branch": "other", "owner": "x" }} {"branch": "other"',
        "files": [inner, {"content": json.dumps(inner)}],
        **call["tool_input"],
        "nested": inner,
        "message": "\\",
    }
    call["other"] = {"tool_input": inner}

    done = run_gate_on(
        json.dumps(call, indent=indent), tmp_path_factory.mktemp("data"), "write"
    )

    assert done.returncode == 2
    assert calls(gh) == [["api", "repos/o/r/contents/intent?ref=main"]]


@pytest.mark.parametrize(
    "arguments",
    [
        '"branch": "other", "branch": "other"',
        '"branch": "a\\/b"',
        '"branch": 5',
        '"branch": null',
        '"branch": ["other"]',
        '"branch": {"branch": "other"}',
        '"branch": ""',
        '"branch": "refs/heads/main"',
        '"branch": "other", "br\\u0061nch": "main"',
        '"branch": "other"}, "tool_input": {"branch": "other"',
    ],
    ids=[
        "twice",
        "backslash",
        "number",
        "null",
        "list",
        "object",
        "empty",
        "full-name",
        "escaped-key",
        "two-inputs",
    ],
)
def test_a_branch_that_is_not_known_is_taken_as_main(
    remote, gh, tmp_path_factory, arguments
):
    gh.intent.write_text(A_LISTING)
    given = (
        f'{{"cwd": "{remote}", "tool_input": '
        f'{{"owner": "o", "repo": "r", {arguments}}}}}'
    )

    done = run_gate_on(given, tmp_path_factory.mktemp("data"), "write")

    assert done.returncode == 2


def test_a_write_that_cannot_be_read_is_refused(tmp_path):
    done = run_gate_on(
        write_call(tmp_path, branch="other")[:-3], tmp_path / "data", "write"
    )

    assert done.returncode == 2
    assert "could not be looked up" in done.stderr


def test_with_no_program_named_for_the_repository_gh_is_run(tmp_path):
    (tmp_path / "gh").write_text(GH_STAND_IN)
    (tmp_path / "gh").chmod(0o755)
    (tmp_path / "main.json").write_text("{}")
    env = environment(tmp_path / "data")
    env["PATH"] = f"{tmp_path}:{env['PATH']}"

    done = subprocess.run(
        [str(GATE), "write"],
        input=write_call(tmp_path),
        env=env,
        capture_output=True,
        text=True,
    )

    assert done.returncode == 0
    assert (tmp_path / "calls").read_text().count("\n") == 2


@pytest.mark.parametrize(("branch", "status"), [("other", 0), ("main", 2)])
def test_a_large_content_is_answered_well_within_the_hooks_minute(
    remote, gh, tmp_path_factory, branch, status
):
    gh.intent.write_text(A_LISTING)
    # Over two megabytes, full of what has to be escaped in JSON.
    content = 'a = "b\\c" {[\n\t' * 150_000
    call = json.loads(write_call(remote, "create_or_update_file"))
    call["tool_input"] = {"content": content, **call["tool_input"], "branch": branch}

    done = subprocess.run(
        [str(GATE), "write"],
        input=json.dumps(call),
        env=environment(tmp_path_factory.mktemp("data")),
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert done.returncode == status


def write_hook() -> tuple[str, dict]:
    """Return the matcher in hooks.json that runs `run-gate write`, and its hook."""
    registered = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    [found] = [
        (entry["matcher"], hook)
        for entry in registered["hooks"]["PreToolUse"]
        for hook in entry["hooks"]
        if hook["command"].endswith('/run-gate" write')
    ]
    return found


@pytest.mark.parametrize("server", ["github", "plugin_github_github"])
@pytest.mark.parametrize("tool", WRITE_TOOLS)
def test_the_write_hook_is_matched_on_a_tool_that_writes(server, tool):
    matcher, hook = write_hook()

    assert re.search(matcher, f"mcp__{server}__{tool}")
    assert (hook["timeout"], hook["onFailure"]) == (60, "block")


@pytest.mark.parametrize(
    "tool",
    [
        "mcp__github__get_file_contents",
        "mcp__github__list_commits",
        "mcp__github__pull_request_read",
        "mcp__github__update_pull_request_branch",
        "Write",
        "Bash",
    ],
)
def test_the_write_hook_is_not_matched_on_another_tool(tool):
    matcher, _ = write_hook()

    assert not re.search(matcher, tool)


@pytest.mark.parametrize("tool", WRITE_TOOLS)
@pytest.mark.parametrize(("branch", "refused"), [("main", True), ("other", False)])
def test_the_registered_hook_and_the_installed_command_judge_a_write(
    remote, gh, tmp_path_factory, tool, branch, refused
):
    gh.intent.write_text(A_LISTING)
    data = tmp_path_factory.mktemp("data")
    install(data, f'exec "{Path(sys.executable).parent / "asdlc"}" "$@"')
    call = json.loads(write_call(remote, tool, branch=branch))
    call["session_id"] = "s"
    _, hook = write_hook()

    done = subprocess.run(
        ["/bin/sh", "-c", hook["command"]],
        input=json.dumps(call),
        env=environment(data),
        capture_output=True,
        text=True,
    )

    assert (done.returncode, done.stderr) == (0, "")
    if refused:
        answer = json.loads(done.stdout)["hookSpecificOutput"]
        assert answer["permissionDecision"] == "deny"
        assert "would move main" in answer["permissionDecisionReason"]
    else:
        assert done.stdout == ""


NOT_CURRENT = "not the current one of this plugin folder"


@pytest.fixture(params=["by", "venv"])
def earlier_only(request, tmp_path_factory) -> Path:
    """A plugin data folder with only an earlier command, one that allows all."""
    data = tmp_path_factory.mktemp("data")
    script = 'cat >/dev/null; echo "$@"'
    if request.param == "by":
        install_marked(data, "other", 1_000, script)
    else:
        install(data, script)
    return data


def assert_refused(done: subprocess.CompletedProcess[str]) -> None:
    assert (done.returncode, done.stdout) == (2, "")
    assert NOT_CURRENT in done.stderr
    assert "start a new session with uv installed and the network up" in done.stderr
    assert "push by hand in a terminal" in done.stderr


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git push -u origin HEAD",
        "git --no-pager -c push.default=current push",
        'git -c user.name="A B" push',
        "cd .\ngit push",
        "git \\\npush",
        "git -C . \\\n    push",
        'echo "git push"',
        "bash -c 'git push'",
        "true;/usr/bin/git push;true",
        "git -C $(git rev-parse --show-toplevel) push",
        "x" * 100_000 + " git push",
    ],
)
def test_an_earlier_command_does_not_judge_a_push(
    repository, earlier_only, hook, command
):
    assert_refused(run_gate(command, repository, earlier_only, hook))


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_a_push_from_a_subfolder_is_not_judged_by_an_earlier_command(
    repository, earlier_only, hook
):
    assert_refused(run_gate("git push", below(repository), earlier_only, hook))


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    "command",
    [
        "git -C {repository} push",
        'git -C "{repository}" push',
        "git -C '{repository}' push",
        "git -C {parent} -C {name} push",
        "git --git-dir x -C {repository} push",
        "git -C ~/{name} push",
        "git -C {repository} fetch && git push",
    ],
)
def test_a_push_to_a_folder_named_from_outside_is_refused(
    repository, tmp_path, earlier_only, hook, command
):
    # A folder with a space in its name, which the quoted forms have to keep whole.
    spaced = "{" in command and ('"' in command or "'" in command)
    name = "a folder" if spaced else "folder"
    folder = shutil.copytree(repository, tmp_path / "home" / name)
    outside = tmp_path / "outside"
    outside.mkdir()
    line = command.format(repository=folder, parent=folder.parent, name=name)
    env = environment(earlier_only) | {"HOME": str(folder.parent)}

    done = subprocess.run(
        [str(GATE), hook],
        input=json.dumps(bash_call(line, outside)),
        env=env,
        capture_output=True,
        text=True,
    )

    assert_refused(done)


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_a_relative_folder_is_read_from_the_calls_own(
    repository, tmp_path, earlier_only, hook
):
    shutil.copytree(repository, tmp_path / "a folder")

    done = run_gate('git -C "a folder" push', tmp_path, earlier_only, hook)

    assert_refused(done)


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_a_push_that_cannot_be_read_out_is_refused(repository, earlier_only, hook):
    given = cut_off(bash_call("git push", repository))

    assert_refused(run_gate_on(given, earlier_only, hook))


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_a_marked_folder_of_its_own_is_given_the_push(repository, tmp_path, hook):
    install(tmp_path, 'cat >/dev/null; echo "$@"', own_folder(tmp_path))
    (own_folder(tmp_path) / "installed").touch()

    done = run_gate("git push", repository, tmp_path, hook)

    assert (done.returncode, done.stdout) == (0, f"hook run {hook}\n")


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    "command",
    [
        "gh pr merge 5",
        "git stash push",
        "ls",
        "git push-all",
        "digit push",
        "git -c alias.x=y log --grep push",
    ],
)
def test_what_pushes_nothing_is_passed_to_the_earlier_command(
    repository, earlier_only, hook, command
):
    call = bash_call(
        command,
        repository,
        tool_input={"description": "git push", "command": command},
    )

    done = run_gate_on(json.dumps(call), earlier_only, hook)

    assert (done.returncode, done.stdout) == (0, f"hook run {hook}\n")


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_a_push_without_asdlc_is_passed_to_the_earlier_command(
    tmp_path, earlier_only, hook
):
    done = run_gate(f"git -C {tmp_path} push", tmp_path, earlier_only, hook)

    assert (done.returncode, done.stdout) == (0, f"hook run {hook}\n")


# Folder names that the input's JSON cannot hold as they are, or may not.
ODD_NAMES = {
    "quote": 'a"b',
    "backslash": "a\\b",
    "tab": "a\tb",
    "newline": "a\nb",
    "newline-at-end": "ab\n",
    "accent": "a\u00e9b",
    "beyond-the-basic-plane": "a\U0001f600b",
    "other-controls": "a\b\f\rb",
    "like-escapes": "a\\n\\u0041b",
}


def odd_folder(tmp_path: Path, name: str, place: str) -> tuple[Path, Path]:
    """Return a new folder under an odd name, and where in it the call is made."""
    root = tmp_path / "odd" / ODD_NAMES[name]
    root.mkdir(parents=True)
    return root, root if place == "top" else below(root)


def written_every_way(call: dict) -> set[str]:
    """Return the call as JSON, with its strings written in more than one way."""
    dumped = [
        json.dumps(call),
        json.dumps(call, ensure_ascii=False),
    ]
    ways = set(dumped)
    for text in dumped:
        # The doubled backslash goes first: after it, each backslash starts an
        # escape, so none of the others is found inside one.
        for old, new in [
            ("\\\\", "\\u005c"),
            ('\\"', "\\u0022"),
            ("\\t", "\\u0009"),
            ("\\n", "\\u000A"),
            ("/", "\\/"),
        ]:
            text = text.replace(old, new)
        assert json.loads(text) == call
        ways.add(text)
    return ways


def merges_and_pushes(cwd: Path) -> list[dict]:
    """Return a push, a merge command and a call to each tool that merges."""
    tools = [
        {"cwd": str(cwd), "tool_name": tool, "tool_input": {"number": 5}}
        for tool in MERGE_TOOLS
    ]
    return [bash_call("git push", cwd), bash_call("gh pr merge 5", cwd), *tools]


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("place", ["top", "below"])
@pytest.mark.parametrize("name", ODD_NAMES)
def test_a_merge_or_push_is_refused_from_a_folder_with_an_odd_name(
    repository_template, tmp_path, broken, hook, place, name
):
    root, cwd = odd_folder(tmp_path, name, place)
    shutil.copytree(repository_template, root, dirs_exist_ok=True)

    for call in merges_and_pushes(cwd):
        for given in written_every_way(call):
            done = run_gate_on(given, broken, hook)

            assert done.returncode == 2, given
            assert "refused" in done.stderr, given


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("place", ["top", "below"])
@pytest.mark.parametrize("name", ODD_NAMES)
def test_a_push_the_current_command_fails_on_is_refused_from_an_odd_folder(
    repository_template, tmp_path, hook, place, name
):
    root, cwd = odd_folder(tmp_path, name, place)
    shutil.copytree(repository_template, root, dirs_exist_ok=True)
    data = tmp_path / "data"
    install(data, "exit 1", own_folder(data))
    (own_folder(data) / "installed").touch()

    for given in written_every_way(bash_call("git push", cwd)):
        done = run_gate_on(given, data, hook)

        assert done.returncode == 2, given
        assert "this merge or push was refused" in done.stderr, given


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("place", ["top", "below"])
@pytest.mark.parametrize("name", ODD_NAMES)
def test_an_odd_folder_without_asdlc_is_left_alone(tmp_path, broken, hook, place, name):
    root, cwd = odd_folder(tmp_path, name, place)
    git(root, "init", "-q", "-b", "main")
    commit_files(root, {"notes.md": "a\n"}, "no intent")

    for call in merges_and_pushes(cwd):
        for given in written_every_way(call):
            done = run_gate_on(given, broken, hook)

            assert (done.returncode, done.stderr) == (0, ""), given


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push"])
def test_only_the_calls_own_cwd_is_its_folder(
    repository_template, tmp_path, broken, hook, command
):
    root, cwd = odd_folder(tmp_path, "quote", "top")
    shutil.copytree(repository_template, root, dirs_exist_ok=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    def given(top: Path, inner: Path) -> str:
        inside = {
            "command": command,
            "cwd": str(inner),
            "description": f'{{"cwd": "{inner}"}}',
        }
        call = bash_call(command, top, tool_input=inside, after=str(inner))
        return json.dumps(call, indent=2)

    assert run_gate_on(given(cwd, elsewhere), broken, hook).returncode == 2
    assert run_gate_on(given(elsewhere, cwd), broken, hook).returncode == 0


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_the_last_cwd_of_the_call_wins(repository, tmp_path, broken, hook):
    def given(first: Path, last: Path) -> str:
        call = json.dumps(bash_call("git push", first))
        return f'{call[:-1]}, "cwd": {json.dumps(str(last))}}}'

    assert run_gate_on(given(tmp_path / "none", repository), broken, hook).returncode
    other = tmp_path.parent
    assert run_gate_on(given(repository, other), broken, hook).returncode == 0


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize("command", ["gh pr merge 5", "git push"])
@pytest.mark.parametrize("name", ODD_NAMES)
def test_a_cut_off_input_is_refused_from_an_odd_folder(
    repository_template, tmp_path, broken, hook, command, name
):
    root, cwd = odd_folder(tmp_path, name, "top")
    shutil.copytree(repository_template, root, dirs_exist_ok=True)
    call = bash_call(command, cwd)
    assert next(iter(call)) == "cwd"

    done = run_gate_on(cut_off(call), broken, hook)

    assert done.returncode == 2
    assert "refused" in done.stderr


@pytest.mark.parametrize("hook", ["merge", "guard"])
def test_an_empty_input_is_answered(tmp_path, broken, hook):
    done = subprocess.run(
        [str(GATE), hook],
        input="",
        env=environment(broken),
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert done.returncode == 0
    assert "not checked" in json.loads(done.stdout)["systemMessage"]


@pytest.mark.parametrize("hook", ["merge", "guard", "write"])
@pytest.mark.parametrize(
    "given", ["\x01", "\x01\n", "\x00\x01"], ids=["alone", "newline", "nul"]
)
@pytest.mark.parametrize("installed", [None, "exit 1", "exit 0"])
@pytest.mark.parametrize("uses", [True, False], ids=["asdlc", "no-repository"])
def test_the_one_control_byte_is_refused_without_waiting(
    repository, tmp_path_factory, hook, given, installed, uses
):
    data = tmp_path_factory.mktemp("data")
    if installed:
        install(data, installed, own_folder(data))
        (own_folder(data) / "installed").touch()
    cwd = repository if uses else tmp_path_factory.mktemp("plain")

    status, said = run_gate_within(given, data, hook, cwd)

    assert status == 2
    assert "single control byte" in said


@pytest.mark.parametrize("hook", ["merge", "guard"])
@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("\x01git push", 2),
        ("git push\x01", 2),
        ("\x01\x01", 0),
        ("x\x01", 0),
        ("\x01x", 0),
    ],
)
def test_an_input_near_the_one_control_byte_is_judged_whole(
    repository, tmp_path_factory, hook, given, expected
):
    data = tmp_path_factory.mktemp("data")

    status, said = run_gate_within(given, data, hook, repository)

    assert status == expected
    assert "single control byte" not in said
