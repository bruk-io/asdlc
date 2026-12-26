"""Reading a shell command line: the commands in it, and where each one runs."""

import re
import shlex
from dataclasses import dataclass
from typing import NamedTuple

_SEPARATORS = re.compile(r"&&|\|\||[;|\n]")
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_GIT_OPTIONS_WITH_A_VALUE = ("-c", "--git-dir", "--work-tree", "--namespace")
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_BREAKS = frozenset("();&|\n")
_REDIRECTS = frozenset("<>")
# A command that runs another: its options that take a value, and how many
# words of its own come before the one it runs.
_WRAPPERS = {
    "timeout": (("-s", "--signal", "-k", "--kill-after"), 1),
    "xargs": (("-I", "-n", "-P", "-L", "-d"), 0),
    "sudo": (("-u", "-g"), 0),
}
# Words that come before the command they run.
_BEFORE = frozenset({"!", "{", "command", "do", "else", "env", "exec", "if"})
_BEFORE_TOO = frozenset({"nohup", "then", "time", "until", "while"})

# What `programs` reads a line by. It shares nothing with the reading above.
# The longest of the operators that start alike comes first.
_OPERATORS = (
    *("<<<", "<<-", "<<", "<&", "<>", "<(", "<"),
    *(">>", ">&", ">|", ">(", ">"),
    *("&&", "&>", "&", "||", "|", ";", "(", ")", "\n"),
)
_DESCRIPTOR = re.compile(r"\d+|\{[A-Za-z_]\w*\}")
_SET = re.compile(r"[A-Za-z_]\w*\+?=")
_SET_IN_ARRAY = re.compile(r"[A-Za-z_]\w*\[.*\]\+?=")
_SETS_PATH = ("PATH=", "PATH+=")
_EXPANSIONS = ("`", "$(", "${", "$'", "((")
_INSTALL = re.compile(r"(?<![\w./-])install(?![\w./-])")
_PASSED_OVER = frozenset(
    {"!", "{", "}", "if", "then", "elif", "else", "fi", "while", "until", "do", "done"}
)
_RUNNERS = frozenset(
    {"command", "env", "exec", "nohup", "sudo", "time", "timeout", "xargs"}
)
_UNJUDGEABLE = frozenset(
    {"[[", "case", "for", "select", "coproc", "function", ".", "source", "eval"}
    | {"export", "unset", "alias", "hash", "which", "type"}
)
_DECLARES = frozenset({"declare", "local", "readonly", "typeset"})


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


def _commands(command: str) -> list[list[str] | str]:
    """Split a line into the words of each command, minding quotes.

    Each parenthesis of a subshell is given in its place, as a string.
    """
    lex = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        tokens = list(lex)
    except ValueError:  # a quote left open: split crudely rather than see nothing
        return [part.split() for part in _SEPARATORS.split(command)]
    found: list[list[str] | str] = [[]]
    target = False
    for token in tokens:
        operator = bool(token) and set(token) <= _BREAKS | _REDIRECTS
        if operator and not set(token) & set("()") and set(token) & set("<>"):
            # `2>&1` and `>file` are not words of the command.
            if found[-1] and found[-1][-1].isdigit():  # a descriptor
                found[-1].pop()
            target = True
        elif operator:
            found.extend(char for char in token if char in "()")
            found.append([])
            target = False
        elif target:
            target = False
        else:
            found[-1].append(token)
    return found


def _substituted(word: str) -> list[str]:
    """Give the command inside each `$(...)` of a word the shell kept whole."""
    inside, at = [], word.find("$(")
    while at >= 0:
        depth, end = 1, at + 2
        while end < len(word) and depth:
            depth += {"(": 1, ")": -1}.get(word[end], 0)
            end += 1
        inside.append(word[at + 2 : end - 1 if not depth else end])
        at = word.find("$(", end)
    return inside


def _unwrapped(words: list[str]) -> list[str]:
    """Drop what comes before the program a command runs."""
    while words:
        if _ASSIGNMENT.match(words[0]) or words[0] in _BEFORE | _BEFORE_TOO:
            words = words[1:]
        elif words[0] in _WRAPPERS:
            values, skip = _WRAPPERS[words[0]]
            at = 1
            while at < len(words) and words[at].startswith("-"):
                at += 2 if words[at] in values else 1
            words = words[at + skip :]
        else:
            break
    return words


def _joined(folder: str, more: str) -> str:
    return more if more.startswith(("/", "~")) or not folder else f"{folder}/{more}"


def parts(command: str, folder: str = "") -> tuple[Part, ...]:
    """Give each command in a line, with the folder it runs in."""
    found: list[Part] = []
    outside: list[str] = []  # the folder each open subshell goes back to
    for words in _commands(_as_read(command)):
        if isinstance(words, str):
            if words == "(":
                outside.append(folder)
            elif outside:
                folder = outside.pop()
            continue
        for word in words:
            for inner in _substituted(word):
                found.extend(parts(inner, folder))
        words = _unwrapped(words)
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


class _Word(NamedTuple):
    """One word of a line, as `programs` reads it."""

    text: str  # with its quotes and backslashes taken off
    bare: str  # what of it comes before the first quote or backslash
    expands: bool  # it holds a `$` that is not quoted


def _continued(line: str, at: int) -> int:
    """Give where the line goes on after the backslash line breaks at `at`."""
    while line.startswith("\\\n", at):
        at += 2
    return at


def _operator(line: str, at: int) -> tuple[str, int]:
    """Give the operator at `at` and where it ends, or "" when there is none."""
    for operator in _OPERATORS:
        end = at
        for index, char in enumerate(operator):
            end = _continued(line, end) if index else end
            if not line.startswith(char, end):
                break
            end += 1
        else:
            return operator, end
    return "", at


def _double_quoted(line: str, at: int) -> tuple[str, str, int] | None:
    """Read from after a double quote to past the one that closes it.

    Give what the quotes hold, the same as it is written, and where the line
    goes on, or None when they are not closed.
    """
    text, written = "", ""
    while (at := _continued(line, at)) < len(line):
        if line[at] == '"':
            return text, written + '"', at + 1
        size = 2 if line[at] == "\\" else 1
        chars = line[at : at + size]
        written += chars
        text += chars[1:] if size == 2 and chars[1:] in ("$", "`", '"', "\\") else chars
        at += size
    return None


def _body(line: str, at: int, end: str, quoted: bool, tabs: bool) -> int:
    """Give where the line goes on after the here-document body that starts at `at`."""
    while at < len(line):
        read = ""
        while True:
            stop = line.find("\n", at)
            stop = len(line) if stop < 0 else stop
            read, at = read + line[at:stop], stop + 1
            backslashes = len(read) - len(read.rstrip("\\"))
            if quoted or not backslashes % 2 or at >= len(line):
                break
            read = read[:-1]
        if (read.lstrip("\t") if tabs else read) == end:
            break
    return at


def _tokens(line: str) -> list[_Word | str] | None:
    """Split a line into words and operators, as `sh` does.

    Comments, backslash line breaks, descriptors and the bodies of
    here-documents are left out. Return None for a line with a quote that is not
    closed, or with something that expands into what cannot be read from it.
    """
    found: list[_Word | str] = []
    written: list[str] = []  # all that is neither in single quotes nor a comment
    bodies: list[tuple[str, bool, bool]] = []  # delimiter, quoted, `<<-`
    heredoc = ""  # the `<<` or `<<-` that still waits for its delimiter
    text, bare, quoted, expands, started = "", "", False, False, False
    at = 0
    while True:
        at = _continued(line, at)
        char = line[at : at + 1]
        operator, end = _operator(line, at)
        if started and (not char or char in " \t" or operator):
            descriptor = operator[:1] in ("<", ">") and _DESCRIPTOR.fullmatch(bare)
            if quoted or not descriptor:
                found.append(_Word(text, bare, expands))
                if heredoc:
                    bodies.append((text, quoted, heredoc == "<<-"))
                    heredoc = ""
            text, bare, quoted, expands, started = "", "", False, False, False
        if not char:
            break
        if operator:
            if operator in ("<(", ">("):
                return None
            found.append(operator)
            written.append(operator)
            heredoc = operator if operator in ("<<", "<<-") else heredoc
            at = end
            if operator == "\n":
                for body in bodies:
                    start, at = at, _body(line, at, *body)
                    written.append(line[start:at])
                bodies = []
        elif char in " \t":
            written.append(char)
            at += 1
        elif char == "#" and not started:
            stop = line.find("\n", at)
            at = len(line) if stop < 0 else stop
        elif char == "'":
            close = line.find("'", at + 1)
            if close < 0:
                return None
            written.append("''")
            text, quoted, started = text + line[at + 1 : close], True, True
            at = close + 1
        elif char == '"':
            read = _double_quoted(line, at + 1)
            if read is None:
                return None
            inside, as_written, at = read
            written.append('"' + as_written)
            text, quoted, started = text + inside, True, True
        elif char == "\\":
            written.append(line[at : at + 2])
            text, quoted, started = text + line[at + 1 : at + 2], True, True
            at += 2
        else:
            written.append(char)
            text, started = text + char, True
            bare = bare if quoted else bare + char
            expands = expands or char == "$"
            at += 1
    seen = "".join(written)
    return None if any(sign in seen for sign in _EXPANSIONS) else found


def _passed_over(words: list[_Word], at: int) -> int:
    """Give where the command starts after the reserved words at `at`."""
    while at < len(words) and words[at].text == words[at].bare in _PASSED_OVER:
        at += 1
    return at


def _names(words: list[_Word]) -> list[str] | None:
    """Give the programs one command runs, or None when its line cannot be judged."""
    at = _passed_over(words, 0)
    while at < len(words) and _SET.match(words[at].bare):
        if words[at].bare.startswith(_SETS_PATH):
            return None
        at += 1
    names: list[str] = []
    while at < len(words):
        name, rest = words[at].text, words[at + 1 :]
        if name in _UNJUDGEABLE or _SET_IN_ARRAY.match(words[at].bare):
            return None
        if name in _DECLARES and any(w.text.startswith(_SETS_PATH) for w in rest):
            return None
        names.append(name)
        if name not in _RUNNERS:
            break
        if any(w.text.startswith(_SETS_PATH) for w in rest):
            return None
        at += 1
        if name == "env":
            # `env` takes any word that holds `=` as an assignment.
            while at < len(words) and not words[at].text.startswith("-"):
                if "=" not in words[at].text:
                    break
                at += 1
        if name == "timeout" and at < len(words) and not words[at].text.startswith("-"):
            if words[at].expands:  # it may be more words than the duration
                break
            at += 1
        if name == "time":
            at = _passed_over(words, at)
        if at < len(words) and words[at].text.startswith("-"):
            # Which word is run cannot be told, so none is given, and any of
            # them may be one that leaves the line out.
            flags = words[at:]
            if name == "command":
                for flag in flags:
                    if not flag.text.startswith("-"):
                        break
                    if set("vV") & set(flag.text):
                        return None
            if any(w.text in _UNJUDGEABLE | {"command"} for w in flags):
                return None
            break
        if at < len(words) and _SET.match(words[at].text):
            break
    return names


def programs(line: str) -> tuple[str, ...]:
    """Give the name of every program a line runs, in order.

    Give nothing for the whole line when any part of it could change which
    programs there are, or keeps a name from being read with certainty.
    """
    tokens = _tokens(line)
    if tokens is None or _INSTALL.search(line):
        return ()
    names: list[str] = []
    words: list[_Word] = []
    target = False  # the next word is what a redirection names
    for token in (*tokens, "\n"):
        if isinstance(token, _Word):
            if token.text == "install":
                return ()
            if not target:
                words.append(token)
            target = False
        elif token.startswith(("<", ">", "&>")):
            target = True
        else:
            # A `(` after a word defines a function or assigns an array.
            if token == "(" and _passed_over(words, 0) < len(words):
                return ()
            found = _names(words)
            if found is None:
                return ()
            names.extend(found)
            words, target = [], False
    return tuple(names)
