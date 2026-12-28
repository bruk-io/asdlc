import io
import json
from pathlib import Path

import pytest

from asdlc.io.hook import (
    FileWrite,
    GatedCall,
    PushLine,
    RepositoryWrite,
    ShellCommand,
    Typed,
    read_file_write,
    read_gated_call,
    read_push_lines,
    read_repository_write,
    read_session,
    read_shell_command,
    read_typed_command,
)


def stream(**payload: object) -> io.StringIO:
    return io.StringIO(json.dumps(payload))


def test_a_write_names_its_file():
    call = stream(
        tool_name="Write", cwd="/repo", tool_input={"file_path": "/repo/a.py"}
    )
    assert read_file_write(call) == FileWrite(Path("/repo/a.py"))


def test_a_relative_path_is_taken_from_the_calls_folder():
    call = stream(tool_name="Edit", cwd="/repo", tool_input={"file_path": "src/a.py"})
    assert read_file_write(call) == FileWrite(Path("/repo/src/a.py"))


def test_a_notebook_edit_names_its_notebook():
    call = stream(
        tool_name="NotebookEdit", cwd="/r", tool_input={"notebook_path": "/r/n.ipynb"}
    )
    assert read_file_write(call) == FileWrite(Path("/r/n.ipynb"))


@pytest.mark.parametrize(
    "payload",
    [
        {"tool_name": "Bash", "tool_input": {"command": "ls"}},
        {"tool_name": "Read", "tool_input": {"file_path": "/repo/a.py"}},
        {"tool_name": "Write", "tool_input": {}},
        {"tool_name": "Write"},
    ],
)
def test_any_other_call_is_not_a_file_write(payload):
    assert read_file_write(stream(**payload)) is None


def test_a_shell_call_gives_its_command_and_folder():
    call = stream(tool_name="Bash", cwd="/repo", tool_input={"command": "git push"})
    assert read_shell_command(call) == ShellCommand("git push", Path("/repo"))


@pytest.mark.parametrize(
    "payload",
    [
        {"tool_name": "Write", "tool_input": {"file_path": "/repo/a.py"}},
        {"tool_name": "Bash", "tool_input": {}},
        {"tool_name": "Bash"},
    ],
)
def test_any_other_call_is_not_a_shell_command(payload):
    assert read_shell_command(stream(**payload)) is None


# The inputs below are shaped as Claude Code 2.1.358 sent them on 2026-12-24, to a
# throwaway plugin whose hooks logged them. Fields nothing reads are left out.


def sent(**payload: object) -> io.StringIO:
    return io.StringIO(json.dumps(payload))


def call(**more: object) -> io.StringIO:
    return sent(
        hook_event_name="PreToolUse",
        session_id="s1",
        cwd="/work",
        tool_name="Bash",
        tool_input={"command": "echo main"},
        **more,
    )


def test_the_main_agents_call_has_its_session_and_no_agent():
    """A main agent's `PreToolUse` carried no `agent_id`."""
    assert read_shell_command(call()) == ShellCommand(
        "echo main", Path("/work"), "s1", ""
    )


@pytest.mark.parametrize("kind", ["general-purpose", "workflow-subagent"])
def test_a_subagents_call_names_its_agent_and_shares_the_session(kind):
    """A subagent's and a Workflow agent's calls both fired `PreToolUse`.

    Each carried `agent_id` and `agent_type`, and the main session's
    `session_id`.
    """
    read = read_shell_command(call(agent_id="a9f8", agent_type=kind))

    assert (read.session, read.agent) == ("s1", "a9f8")


def expansion(**more: object) -> io.StringIO:
    return sent(
        hook_event_name="UserPromptExpansion",
        session_id="s1",
        expansion_type="slash_command",
        command_name="probe:allow",
        command_source="plugin",
        prompt="/probe:allow",
        **more,
    )


def test_a_typed_plugin_command_is_read_by_its_full_name():
    """Typing a plugin command fired `UserPromptExpansion`, and so did `claude -p`.

    A headless run whose prompt is the command counts as typed, so an agent with
    a shell can start one. A scheduled task's prompt holding the command fired
    `UserPromptSubmit` and no expansion, though the model could then load the
    command's text through the Skill tool. A typed `/loop` expanded as `loop`,
    and each of its iterations fired `UserPromptSubmit` and no expansion. A
    prompt that only mentioned the command fired no expansion.
    """
    assert read_typed_command(expansion()) == Typed("probe:allow", "s1")


def test_a_submitted_prompt_is_not_a_typed_command():
    """`UserPromptSubmit` also fired for a subagent's report and a task notice.

    `/clear` ended the session, so a new `session_id` followed it, and
    compaction did not. After `/clear` a variable that a `startup|resume|fork`
    `SessionStart` hook had written to `CLAUDE_ENV_FILE` was gone, and a
    `clear|compact` hook writing it again brought it back. After compaction with
    no such hook the variable was still there.
    """
    submitted = sent(
        hook_event_name="UserPromptSubmit", session_id="s1", prompt="/probe:allow"
    )

    assert read_typed_command(submitted) is None


def test_any_events_session_can_be_read():
    assert read_session(sent(hook_event_name="SessionEnd", session_id="s1")) == "s1"
    assert read_session(sent(hook_event_name="SessionEnd")) == ""


def test_a_shell_command_and_a_tool_that_merges_are_gated_calls():
    assert read_gated_call(call()) == GatedCall("echo main", Path("/work"), "s1", "")

    tool = sent(tool_name="mcp__github__merge_pull_request", session_id="s1", cwd="/w")
    assert read_gated_call(tool) == GatedCall("", Path("/w"), "s1", "")


@pytest.mark.parametrize(
    ("tool_input", "named"),
    [
        ({"owner": "o", "repo": "r", "pullNumber": 5}, ("o", "r")),
        ({"owner": "o", "repo": 5}, ("o", "")),
        ({"owner": "o"}, None),
        ({"pullRequestId": "PR_1"}, None),
    ],
    ids=["both", "not-a-string", "owner-alone", "neither"],
)
def test_a_tool_that_merges_gives_the_repository_it_names(tool_input, named):
    tool = sent(tool_name="mcp__github__merge_pull_request", tool_input=tool_input)

    assert read_gated_call(tool).named == named


def test_any_other_tool_is_not_a_gated_call():
    assert read_gated_call(sent(tool_name="mcp__github__get_pull_request")) is None
    assert read_gated_call(sent(tool_name="Write", tool_input={})) is None


@pytest.mark.parametrize(
    "tool",
    ["enable_pull_request_auto_merge", "enable_pull_request_automerge"]
    + ["enable_pr_auto_merge"],
)
def test_each_spelling_of_auto_merge_is_gated(tool):
    assert read_gated_call(sent(tool_name=f"mcp__github__{tool}", cwd="/w"))


WRITING_TOOLS = ["push_files", "create_or_update_file", "delete_file"]
TARGET = {"owner": "o", "repo": "r", "branch": "task/x"}


def write(tool: str, tool_input: dict[str, object], **more: object) -> io.StringIO:
    return sent(tool_name=f"mcp__github__{tool}", tool_input=tool_input, **more)


@pytest.mark.parametrize("tool", WRITING_TOOLS)
def test_each_writing_tool_gives_its_repository_and_branch(tool):
    read = read_repository_write(
        write(tool, TARGET, cwd="/w", session_id="s1", agent_id="a9f8")
    )

    assert read == RepositoryWrite("o", "r", "task/x", Path("/w"), "s1", "a9f8")


@pytest.mark.parametrize(
    "tool",
    ["mcp__github__get_file_contents", "mcp__github__delete_files", "push_files"],
)
def test_any_other_tool_is_not_a_repository_write(tool):
    assert read_repository_write(sent(tool_name=tool, tool_input=TARGET)) is None


@pytest.mark.parametrize("field", ["owner", "repo"])
def test_a_call_with_no_owner_or_no_repository_is_not_a_write(field):
    rest = {name: value for name, value in TARGET.items() if name != field}

    assert read_repository_write(write("push_files", rest)) is None


@pytest.mark.parametrize("given", [{}, {"branch": ""}, {"branch": None}, {"branch": 1}])
def test_a_branch_that_is_not_named_is_read_as_empty(given):
    read = read_repository_write(
        write("delete_file", {"owner": "o", "repo": "r"} | given)
    )

    assert read == RepositoryWrite("o", "r", "", Path("."), "", "")


def test_the_lines_git_writes_give_each_ref_it_sends():
    sent = (
        f"refs/heads/a {'1' * 40} refs/heads/b {'0' * 40}\n"
        f"HEAD@{{1 day ago}} {'2' * 40} refs/heads/c {'3' * 40}\n"
    )
    assert read_push_lines(io.StringIO(sent)) == (
        PushLine("refs/heads/a", "1" * 40, "refs/heads/b", "0" * 40),
        PushLine("HEAD@{1 day ago}", "2" * 40, "refs/heads/c", "3" * 40),
    )


@pytest.mark.parametrize("length", [40, 64], ids=["sha1", "sha256"])
def test_a_local_commit_of_all_zeros_is_a_deletion(length):
    zeros, commit = "0" * length, "1" * length
    sent = (
        f"(delete) {zeros} refs/heads/old {commit}\n"
        f"refs/heads/new {commit} refs/heads/new {zeros}\n"
    )
    assert [line.deletion for line in read_push_lines(io.StringIO(sent))] == [
        True,
        False,
    ]


def test_a_push_that_sends_nothing_gives_no_line():
    assert read_push_lines(io.StringIO("")) == ()
