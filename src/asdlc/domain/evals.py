"""An eval case: one real task, and what an acceptable result of it looks like.

A case is a TOML file, `.asdlc/evals/<name>.toml`, that a person reads and may
edit. The standard library reads TOML and does not write it, so the little that a
case holds is written here.
"""

import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

FOLDER = ".asdlc/evals"
_LISTS = ("checks", "may_change", "grading")
_ESCAPES = {"\\": "\\\\", '"': '\\"', "\r": "\\r"}


@dataclass(frozen=True)
class Case:
    """One task replayed.

    The run starts at the commit `start` and is given `prompt`. It passes when
    every line of `checks` exits 0 and it changed no file outside `may_change`.
    The files in `grading`, as they are at the commit `graded_at`, are added only
    after the run.
    """

    name: str
    prompt: str
    start: str
    checks: tuple[str, ...]
    may_change: tuple[str, ...]
    graded_at: str = ""
    grading: tuple[str, ...] = ()


def _escaped(character: str) -> str:
    if found := _ESCAPES.get(character):
        return found
    code = ord(character)
    if (code < 32 and character not in "\n\t") or code == 127:
        return f"\\u{code:04X}"
    return character


def _text(value: str) -> str:
    """Write a TOML string; one of several lines stays on several lines."""
    body = "".join(map(_escaped, value))
    # A newline straight after the opening quotes is not part of the string.
    return f'"""\n{body}"""' if "\n" in value else f'"{body}"'


def _list(values: Sequence[str]) -> str:
    if not values:
        return "[]"
    return "[\n" + "".join(f"    {_text(value)},\n" for value in values) + "]"


def written(case: Case) -> str:
    """Give the text of a case's file."""
    lines = [
        f"from = {_text(case.start)}",
        f"prompt = {_text(case.prompt)}",
        f"checks = {_list(case.checks)}",
        f"may_change = {_list(case.may_change)}",
        f"graded_at = {_text(case.graded_at)}",
        f"grading = {_list(case.grading)}",
    ]
    return "\n".join(lines) + "\n"


def read(name: str, text: str) -> Case | str:
    """Read a case's file; give what is wrong with it when it is not one."""
    try:
        held = tomllib.loads(text)
    except tomllib.TOMLDecodeError as problem:
        return f"it is not TOML: {problem}"
    for key in ("from", "prompt"):
        if not isinstance(held.get(key), str) or not held[key].strip():
            return f"it has no `{key}`"
    lists = {key: held.get(key, []) for key in _LISTS}
    for key, values in lists.items():
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            return f"`{key}` is not a list of strings"
    for key in ("checks", "may_change"):
        if not lists[key]:
            return f"it has no `{key}`, so nothing would judge a run"
    graded_at = held.get("graded_at", "")
    if not isinstance(graded_at, str) or (lists["grading"] and not graded_at):
        return "it has `grading` files and no `graded_at` commit to take them from"
    return Case(
        name,
        held["prompt"],
        held["from"],
        tuple(lists["checks"]),
        tuple(lists["may_change"]),
        graded_at,
        tuple(lists["grading"]),
    )


def _is_test(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return (
        "tests" in parts[:-1]
        or "test" in parts[:-1]
        or parts[-1].startswith("test_")
        or PurePosixPath(path).stem.endswith(("_test", ".test", ".spec"))
    )


def task_prompt(task_id: str, task: str) -> str:
    """Give the prompt for a task's case: its task.md, and where the rest is."""
    slug = task_id.partition("/")[0]
    return (
        f"Build the task {task_id}. Its plan and spec are under intent/{slug}/. "
        f"Change the files in this folder, and add the tests the task asks for.\n\n"
        f"{task}"
    )


@dataclass(frozen=True)
class Merged:
    """A merged pull request, as much as a case is made from."""

    number: int
    branch: str
    title: str
    body: str
    start: str  # the commit it left main at
    merge: str
    changed: tuple[tuple[str, str], ...]  # (status letter, path), as main saw it
    task: str | None  # its task.md at `start`, when it built a task


def drafted(name: str, pull: Merged, checks: Sequence[str]) -> Case:
    """Make a case from a merged pull request, for a person to read over."""
    if pull.task is None:
        prompt = f"{pull.title}\n\n{pull.body}".strip()
    else:
        prompt = task_prompt(pull.branch.removeprefix("task/"), pull.task)
    changed = tuple(path for _, path in pull.changed)
    tests = tuple(
        path for status, path in pull.changed if status != "D" and _is_test(path)
    )
    return Case(name, prompt, pull.start, tuple(checks), changed, pull.merge, tests)
