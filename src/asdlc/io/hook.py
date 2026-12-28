"""What a hook is given on a stream: Claude Code's tool call, or git's refs."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

_WRITES = ("Edit", "Write", "NotebookEdit")
# Servers spell auto-merge several ways.
_MERGING_TOOL = re.compile(
    r"__(merge_pull_request|enable_(pr|pull_request)_auto_?merge)$"
)
_WRITING_TOOL = re.compile(r"mcp__.*__(push_files|create_or_update_file|delete_file)")


@dataclass(frozen=True)
class FileWrite:
    """A tool call that writes one file."""

    path: Path


def read_file_write(stream: TextIO) -> FileWrite | None:
    """Read a hook payload and give the file it writes; None for any other call.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    payload = json.load(stream)
    tool_input = payload.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if payload.get("tool_name") not in _WRITES or not target:
        return None
    path = Path(target)
    return FileWrite(
        path if path.is_absolute() else Path(payload.get("cwd") or ".") / path
    )


@dataclass(frozen=True)
class ShellCommand:
    """A tool call that runs a shell command, and the folder it runs in.

    `session` is shared by a session's main agent and its subagents. `agent` is
    a subagent's id, and empty for the main agent.
    """

    text: str
    cwd: Path
    session: str = ""
    agent: str = ""


@dataclass(frozen=True)
class Typed:
    """A slash command a prompt expanded, and the session it was in."""

    command: str
    session: str


def read_shell_command(stream: TextIO) -> ShellCommand | None:
    """Read a hook payload and give the command it runs; None for any other call.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    payload = json.load(stream)
    command = (payload.get("tool_input") or {}).get("command")
    if payload.get("tool_name") != "Bash" or not command:
        return None
    return ShellCommand(
        command,
        Path(payload.get("cwd") or "."),
        payload.get("session_id") or "",
        payload.get("agent_id") or "",
    )


@dataclass(frozen=True)
class GatedCall:
    """A tool call that may merge: a shell command, or a tool that merges.

    `command` is empty for the tool. `named` is the owner and repository its
    input gives, and None when it does not give both. A name that is not a
    string is given as empty.
    """

    command: str
    cwd: Path
    session: str
    agent: str
    named: tuple[str, str] | None = None


def _named_repository(tool_input: Mapping[str, object]) -> tuple[str, str] | None:
    """Give the owner and repository a tool's input names, when it names both."""
    given = (tool_input.get("owner"), tool_input.get("repo"))
    if not all(given):
        return None
    owner, repo = (name if isinstance(name, str) else "" for name in given)
    return owner, repo


def read_gated_call(stream: TextIO) -> GatedCall | None:
    """Read a hook payload and give a call that may merge; None for any other.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    payload = json.load(stream)
    name = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command") or ""
    merges = name.startswith("mcp__") and bool(_MERGING_TOOL.search(name))
    if not (merges or name == "Bash" and command):
        return None
    return GatedCall(
        "" if merges else command,
        Path(payload.get("cwd") or "."),
        payload.get("session_id") or "",
        payload.get("agent_id") or "",
        _named_repository(tool_input) if merges else None,
    )


@dataclass(frozen=True)
class RepositoryWrite:
    """A tool call that commits to a branch of a GitHub repository.

    `branch` is empty when the call names none.
    """

    owner: str
    repo: str
    branch: str
    cwd: Path
    session: str
    agent: str


def read_repository_write(stream: TextIO) -> RepositoryWrite | None:
    """Read a hook payload and give its write to GitHub; None for any other call.

    A call with no `owner` or no `repo` names no repository, and is no write.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    payload = json.load(stream)
    tool_input = payload.get("tool_input") or {}
    owner, repo = tool_input.get("owner"), tool_input.get("repo")
    if not _WRITING_TOOL.fullmatch(payload.get("tool_name") or ""):
        return None
    if not (owner and repo):
        return None
    branch = tool_input.get("branch")
    return RepositoryWrite(
        owner,
        repo,
        branch if isinstance(branch, str) else "",
        Path(payload.get("cwd") or "."),
        payload.get("session_id") or "",
        payload.get("agent_id") or "",
    )


def read_typed_command(stream: TextIO) -> Typed | None:
    """Read a hook payload and give the slash command a person's prompt expanded.

    None for any other event. Only `UserPromptExpansion` is read:
    `UserPromptSubmit` fires for prompts no person typed.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    payload = json.load(stream)
    command = payload.get("command_name")
    if payload.get("hook_event_name") != "UserPromptExpansion" or not command:
        return None
    return Typed(command, payload.get("session_id") or "")


@dataclass(frozen=True)
class PushLine:
    """One line git writes to a `pre-push` hook: a ref it is about to send."""

    local_ref: str
    local_commit: str
    remote_ref: str
    remote_commit: str

    @property
    def deletion(self) -> bool:
        """Say whether the line deletes the remote ref: git sends it all zeros."""
        return not self.local_commit.strip("0")


def read_push_lines(stream: TextIO) -> tuple[PushLine, ...]:
    """Read the lines git writes to a `pre-push` hook, one for each ref.

    The local ref is split off last: one such as `HEAD@{1 day ago}` holds spaces.

    Raises:
        ValueError: A line does not hold the four fields git writes.
    """
    found = []
    for line in filter(None, stream.read().split("\n")):
        local_ref, local_commit, remote_ref, remote_commit = line.rsplit(" ", 3)
        found.append(PushLine(local_ref, local_commit, remote_ref, remote_commit))
    return tuple(found)


def read_session(stream: TextIO) -> str:
    """Read a hook payload and give the id of the session it is from.

    Raises:
        json.JSONDecodeError: The stream did not hold the JSON a hook is sent.
    """
    return json.load(stream).get("session_id") or ""
