"""Files on disk: the documents' text, and where a path sits in a repository."""

from importlib import resources
from pathlib import Path


def is_folder(path: Path) -> bool:
    """Say whether a path is a folder that exists."""
    return path.is_dir()


def _why_unread(file: Path, error: UnicodeDecodeError | OSError) -> str:
    """Name why an entry could not be read; another failure is given in its words."""
    if isinstance(error, UnicodeDecodeError):
        return "not-utf-8"
    if file.is_symlink() and not file.exists():
        return "dangling-symlink"
    if file.is_dir():
        return "directory"
    if isinstance(error, PermissionError):
        return "permission"
    return error.strerror or str(error)


def document_texts(
    root: Path,
) -> tuple[tuple[tuple[str, str], ...], tuple[tuple[str, str], ...]]:
    """Read every Markdown entry under `root/intent`.

    Give `(path from root, text)` for each that could be read, and
    `(path from root, reason)` for each that could not.
    """
    texts: list[tuple[str, str]] = []
    unreadable: list[tuple[str, str]] = []
    for file in sorted((root / "intent").rglob("*.md")):
        path = file.relative_to(root).as_posix()
        try:
            texts.append((path, file.read_text(encoding="utf-8")))
        except (UnicodeDecodeError, OSError) as error:
            unreadable.append((path, _why_unread(file, error)))
    return tuple(texts), tuple(unreadable)


def named_texts(folder: Path, suffix: str) -> tuple[tuple[str, str], ...]:
    """Read every file of a suffix in a folder as `(name without it, text)`."""
    found = sorted(folder.glob(f"*{suffix}"))
    return tuple((file.stem, file.read_text()) for file in found)


def template(kind: str) -> str:
    """Give the template that ships with asdlc for a kind of document."""
    return resources.files("asdlc").joinpath("templates", f"{kind}.md").read_text()


def write_new(path: Path, text: str) -> bool:
    """Write a file that must not exist yet; False, writing nothing, when it does."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def has_file(path: Path) -> bool:
    """Say whether a file is there, without reading it."""
    return path.is_file()


def read_text(path: Path) -> str | None:
    """Give a file's text; None when there is no such file."""
    return path.read_text() if path.is_file() else None


def read_utf8(path: Path) -> tuple[str | None, bool]:
    """Give a file's text, and whether the file is there and is not UTF-8.

    With no file it is `(None, False)`, and for one that is not UTF-8 `(None, True)`.
    """
    try:
        return read_text(path), False
    except UnicodeDecodeError:
        return None, True


def read_exact(path: Path) -> tuple[str | None, bool]:
    """Give a file's text with its line endings as they are, and whether it is UTF-8.

    The pair is the one `read_utf8` gives: with no file it is `(None, False)`, and
    for one that is not UTF-8 `(None, True)`.
    """
    try:
        return (path.read_bytes().decode() if path.is_file() else None), False
    except UnicodeDecodeError:
        return None, True


def write_exact(path: Path, text: str) -> None:
    """Write over a file, changing no line ending."""
    path.write_bytes(text.encode())


def write_program(path: Path, text: str) -> None:
    """Write a file a person or git can run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def home_spellings() -> tuple[str, str]:
    """Give the home folder as it is named, and where that leads as a symlink."""
    home = Path.home()
    return str(home), str(home.resolve())


def nearest_folder(path: Path) -> Path:
    """Give the closest folder above a path that exists; the file may not yet."""
    return next(parent for parent in path.parents if parent.is_dir())


def inside(path: Path, root: Path) -> str | None:
    """Give a path relative to `root` with forward slashes; None when it is outside."""
    resolved, top = path.resolve(), root.resolve()
    if not resolved.is_relative_to(top):
        return None
    return resolved.relative_to(top).as_posix()


def skill_names(root: Path) -> tuple[str, ...]:
    """Name the folders under `root/.claude/skills` that hold a `SKILL.md`."""
    found = (root / ".claude" / "skills").glob("*/SKILL.md")
    return tuple(sorted(file.parent.name for file in found if file.is_file()))
