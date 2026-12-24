"""Reading a shell command line: the commands in it, and where each one runs."""

import re
import shlex
from dataclasses import dataclass

_SEPARATORS = re.compile(r"&&|\|\||[;|\n]")
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_GIT_OPTIONS_WITH_A_VALUE = ("-c", "--git-dir", "--work-tree", "--namespace")
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_BREAKS = frozenset("();&|\n")
# Words that come before the command they run.
_BEFORE = frozenset({"!", "{", "command", "do", "else", "env", "exec", "if"})
_BEFORE_TOO = frozenset({"nohup", "then", "time", "until", "while"})


@dataclass(frozen=True)
class Part:
    """One command of a line, and the folder it runs in.

    `folder` is what `cd` and `git -C` before it add up to, from the folder the
    line is run in, and empty when that is the folder.
    """

    words: tuple[str, ...]
    folder: str


def _past_bodies(command: str, at: int, ends: list[str]) -> int:
    """Give where the line resumes after the here-documents that start at `at`.

    A word with no closing line is not a here-document, such as the `n` of a
    shift in `$((1<<n))`, so nothing is skipped for it.
    """
    for end in ends:
        closing = re.compile(rf"^[ \t]*{end}[ \t]*$", re.MULTILINE).search(command, at)
        if closing:
            at = closing.end() + 1
    return at


def _as_read(command: str) -> str:
    """Drop what the shell does not read as commands.

    That is comments, backslash line breaks and the bodies of here-documents,
    none of which `shlex` gets right by itself.
    """
    kept: list[str] = []
    ends: list[str] = []
    quote, at = "", 0
    while at < len(command):
        char = command[at]
        if char == "\\" and quote != "'":
            pair = command[at : at + 2]
            kept.append("" if pair == "\\\n" else pair)
            at += 2
            continue
        if command.startswith("<<<", at):
            kept.append("<<<")
            at += 3
            continue
        if quote != "'" and (found := _HEREDOC.match(command, at)):
            ends.append(found[2])
            kept.append(found[0])
            at = found.end()
            continue
        if quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and (not at or command[at - 1] in " \t\n;&|()"):
            end = command.find("\n", at)
            at = len(command) if end < 0 else end
            continue
        kept.append(char)
        at += 1
        if char == "\n" and ends:
            at = _past_bodies(command, at, ends)
            ends = []
    return "".join(kept)


def _commands(command: str) -> list[list[str]]:
    """Split a line into the words of each command, minding quotes."""
    lex = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        tokens = list(lex)
    except ValueError:  # a quote left open: split crudely rather than see nothing
        return [part.split() for part in _SEPARATORS.split(command)]
    found: list[list[str]] = [[]]
    for token in tokens:
        if token and set(token) <= _BREAKS:
            found.append([])
        else:
            found[-1].append(token)
    return found


def _joined(folder: str, more: str) -> str:
    return more if more.startswith(("/", "~")) or not folder else f"{folder}/{more}"


def parts(command: str) -> tuple[Part, ...]:
    """Give each command in a line, with the folder it runs in."""
    found, folder = [], ""
    for words in _commands(_as_read(command)):
        while words and (
            _ASSIGNMENT.match(words[0]) or words[0] in _BEFORE | _BEFORE_TOO
        ):
            words = words[1:]
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            folder = _joined(folder, words[-1])
            continue
        here = folder
        if words[0] == "git":
            at = 1
            while at < len(words) and words[at].startswith("-"):
                if words[at] == "-C" and at + 1 < len(words):
                    here = _joined(here, words[at + 1])
                at += 2 if words[at] in ("-C", *_GIT_OPTIONS_WITH_A_VALUE) else 1
        found.append(Part(tuple(words), here))
    return tuple(found)


def push_folder(command: str) -> str | None:
    """Say where a command runs `git push`: the `-C` folder, or "" for where it is run.

    Return None when no part of the command is a git push. A part that cannot be
    read as words is passed over, so this never mistakes one for a push.
    """
    for part in _SEPARATORS.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        while words and _ASSIGNMENT.match(words[0]):
            words = words[1:]
        if not words or words[0] != "git":
            continue
        folder = ""
        at = 1
        while at < len(words) and words[at].startswith("-"):
            if words[at] == "-C" and at + 1 < len(words):
                folder = words[at + 1]
                at += 2
            elif words[at] in _GIT_OPTIONS_WITH_A_VALUE:
                at += 2
            else:
                at += 1
        if at < len(words) and words[at] == "push":
            return folder
    return None
