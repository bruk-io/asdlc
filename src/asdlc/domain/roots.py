"""The folder a command is to read or write to: whether it may be.

A folder with no documents reads as a repository with none, so a wrong root
would pass as a clean one. A new document is written under the repository's top,
so a root below it would be written outside of. Nothing here touches the disk:
the facts are handed over as plain data.
"""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class Root:
    """What is read about a root before any document is read or written."""

    folder: bool  # it is a folder that exists
    given: bool  # `--root` named it
    in_git_folder: bool  # it is inside git's own folder
    below: str | None  # where it sits below its top, "." at it; None with no top


class Refusal(StrEnum):
    """Why a root is not read."""

    NO_FOLDER = "no folder"
    IN_GIT_FOLDER = "in git's folder"
    BELOW_TOP = "below the top"


def refusal(root: Root) -> Refusal | None:
    """Say why a root is not read; None when it is."""
    if not root.folder:
        return Refusal.NO_FOLDER
    if root.given:
        return None
    if root.in_git_folder:
        return Refusal.IN_GIT_FOLDER
    if root.below not in (None, "."):
        return Refusal.BELOW_TOP
    return None


def refuses_new(root: Root) -> bool:
    """Say whether a new command refuses a root: one `--root` named below its top."""
    return root.given and root.below not in (None, ".")
