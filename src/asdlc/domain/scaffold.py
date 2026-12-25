"""A new document's first text: a template's body under filled-in frontmatter."""

import re
from collections.abc import Mapping, Sequence

from asdlc.domain.documents import Kind, frontmatter

_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
_HEADING = re.compile(r"^# .*$", re.MULTILINE)
_KINDS = {
    Kind.INTENT: "Intent",
    Kind.SPEC: "Spec",
    Kind.PLAN: "Plan",
    Kind.TASK: "Task",
    Kind.CLOSED: "Closed",
}


def well_named(name: str) -> bool:
    """Say whether a slug or a task folder is lowercase words joined by hyphens."""
    return _NAME.fullmatch(name) is not None


def _value(value: str | Sequence[str]) -> str:
    return value if isinstance(value, str) else f"[{', '.join(value)}]"


def document(
    kind: Kind,
    template: str,
    fields: Mapping[str, str | Sequence[str]],
    title: str = "",
) -> str:
    """Write a document's starting text.

    The frontmatter is built from `fields`, in the order given, so nothing in it
    is left for a model to get wrong. The body is the template's, with its
    heading replaced by `title` when one is given.
    """
    _, body, _ = frontmatter(template)
    lines = [
        f"kind: {kind}",
        *(f"{key}: {_value(value)}" for key, value in fields.items()),
    ]
    if title:
        heading = f"# {_KINDS[kind]}: {title}"
        # A function's result goes in as it is; a string's backslashes are read.
        body = _HEADING.sub(lambda _: heading, body, count=1)
    return "---\n" + "\n".join(lines) + "\n---\n" + body


def with_policies(text: str, names: Sequence[str]) -> str | None:
    """Write the `policies` line into a document's frontmatter.

    An existing line is replaced where it is, and a missing one is added under
    `kind:`. Every other byte stays, line endings among them. Give None when the
    frontmatter has neither line, or is not closed, so there is no place for it.
    """
    lines = text.split("\n")
    bare = [line.removesuffix("\r") for line in lines]
    end = next((i for i in range(1, len(bare)) if bare[i] == "---"), None)
    if bare[0] != "---" or end is None:
        return None
    keys = {bare[i].partition(":")[0]: i for i in range(1, end)}
    at = keys.get("policies", keys.get("kind"))
    if at is None:
        return None
    ending = lines[at][len(bare[at]) :]
    written = f"policies: {_value(names)}{ending}"
    replaced = 1 if "policies" in keys else 0
    lines[at + 1 - replaced : at + 1] = [written]
    return "\n".join(lines)


def path(kind: Kind, slug: str, task: str | None = None) -> str:
    """Give the path, from the repository root, of the document of a kind."""
    folder = f"intent/{slug}" if task is None else f"intent/{slug}/tasks/{task}"
    return f"{folder}/{kind}.md"
