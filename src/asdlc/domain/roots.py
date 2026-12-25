"""The folder a command is to read: whether it may be read.

A folder with no documents reads as a repository with none, so a wrong root
would pass as a clean one. Nothing here touches the disk: the facts are handed
over as plain data.
"""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class Root:
    """What is read about a root before any document is."""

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
