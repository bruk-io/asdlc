"""What asdlc writes on a task's pull request."""

import re
from collections.abc import Sequence

from asdlc.domain import scaffold
from asdlc.domain.documents import Kind, qualify
from asdlc.domain.tasks import Task


def title(task: Task) -> str:
    """Give the title of a task's pull request."""
    return f"Task: {task.title}"


def description(task: Task) -> str:
    """Word the description of the draft pull request a start opens.

    It names the task's `task.md` and each requirement the task delivers.
    """
    document = scaffold.path(Kind.TASK, task.slug, task.name)
    delivered = "\n".join(f"- {qualify(task.slug, ref)}" for ref in task.delivers)
    parts = [
        f"Builds `{document}`.",
        f"Delivers:\n\n{delivered}" if delivered else "",
        "`asdlc task start` opened this as a draft before any work was done.",
    ]
    return "\n\n".join(part for part in parts if part) + "\n"


def _fenced(text: str) -> str:
    """Put text in a fenced block that nothing inside it can end."""
    longest = max((len(run) for run in re.findall("`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    end = "" if not text or text.endswith("\n") else "\n"
    return f"{fence}\n{text}{end}{fence}"


def comment(
    commit: str,
    results: Sequence[tuple[str, int, str]],
    left: Sequence[str],
    marked: Sequence[tuple[str, Sequence[str]]] = (),
    message: str = "",
    faults: Sequence[str] = (),
) -> str:
    """Word the comment `task stop` adds: what the checks did, and on which commit.

    Each result is `(command line, exit status, what it printed)`. `left` are the
    files the checks left changed or untracked. `marked` holds each file the
    guard marked, with the messages of the commits that changed it, and `message`
    is what `--message` gave. `faults` names each commit that breaks a rule.
    """
    parts = [f"`asdlc task stop` ran the checks on {commit}."]
    for line, status, printed in results:
        parts += [_fenced(line), f"Exit status {status}.", _fenced(printed)]
    if left:
        files = "\n".join(left)
        parts += ["The checks left these files changed or untracked:", _fenced(files)]
    for path, messages in marked:
        parts.append(f"This branch changes `{path}`, which is accepted work:")
        parts += [_fenced(each) for each in messages]
    if faults:
        broken = "\n".join(faults)
        parts += ["This stays a draft, because of these commits:", _fenced(broken)]
    if message:
        parts.append(message)
    return "\n\n".join(parts) + "\n"


def plan_comment(commit: str, message: str = "") -> str:
    """Word the comment for a branch that holds only a task's plan."""
    parts = [
        f"`asdlc task stop` ran no check. At {commit} this branch holds only the "
        "task's plan, which is there to be read before any code is written."
    ]
    if message:
        parts.append(message)
    return "\n\n".join(parts) + "\n"
