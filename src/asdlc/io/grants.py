"""The grants a person typed: one empty file for each session, named for it."""

import re
from pathlib import Path

# A session id names a file, so it can hold nothing that leaves the folder.
_SESSION = re.compile(r"[A-Za-z0-9_-]+")


def _grant(folder: Path, session: str) -> Path | None:
    return folder / session if _SESSION.fullmatch(session) else None


def write(folder: Path, session: str) -> bool:
    """Record a session's grant; False when the id cannot name a file."""
    path = _grant(folder, session)
    if path is None:
        return False
    folder.mkdir(parents=True, exist_ok=True)
    path.touch()
    return True


def held(folder: Path, session: str) -> bool:
    """Say whether a session has a grant."""
    path = _grant(folder, session)
    return path is not None and path.is_file()


def remove(folder: Path, session: str) -> None:
    """End a session's grant, if it has one."""
    path = _grant(folder, session)
    if path is not None:
        path.unlink(missing_ok=True)
