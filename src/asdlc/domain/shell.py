"""Reading a shell command line: the commands in it, and where each one runs."""

import re
import shlex
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import NamedTuple

_SEPARATORS = re.compile(r"&&|\|\||[;|\n]")
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_GIT_OPTIONS_WITH_A_VALUE = ("-c", "--git-dir", "--work-tree", "--namespace")
_HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_BREAKS = frozenset("();&|\n")
_REDIRECTS = frozenset("<>")
# What `parts` puts before a backtick the shell runs: the number of the command
# kept for it, between two characters that are first taken out of the line.
_MARKER = re.compile("\x01(\\d+)\x02")
_MARKER_ENDS = str.maketrans("", "", "\x01\x02")
_ESCAPED_IN_BACKTICKS = re.compile(r"\\([`\\$])")
# Between double quotes the shell takes the backslash off a double quote too.
_ESCAPED_IN_QUOTED_BACKTICKS = re.compile(r'\\([`\\$"])')
# What ends a word, so that a `#` after it starts a comment.
_BEFORE_A_COMMENT = frozenset(" \t\r\n;&|()<>")
# A command that runs another: its options that take a value, and how many
# words of its own come before the one it runs.
_WRAPPERS: dict[str, tuple[tuple[str, ...], int]] = {
    "command": ((), 0),
    "env": (("-u", "--unset"), 0),
    "nice": (("-n", "--adjustment"), 0),
    "sudo": (("-u", "-g"), 0),
    "time": ((), 0),
    "timeout": (("-s", "--signal", "-k", "--kill-after"), 1),
    "xargs": (("-I", "-n", "-P", "-L", "-d"), 0),
}
# The wrappers known by the last part of a path too.
_KNOWN_BY_PATH = frozenset({"env", "nice"})
# Words that come before the command they run.
_BEFORE = frozenset({"!", "{", "do", "elif", "else", "exec", "if"})
_BEFORE_TOO = frozenset({"nohup", "then", "until", "while"})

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
    words: list[str] = []
    found: list[list[str] | str] = [words]
    target = False
    for token in tokens:
        operator = bool(token) and set(token) <= _BREAKS | _REDIRECTS
        if operator and not set(token) & set("()") and set(token) & set("<>"):
            # `2>&1` and `>file` are not words of the command.
            if words and words[-1].isdigit():  # a descriptor
                words.pop()
            target = True
        elif operator:
            found.extend(char for char in token if char in "()")
            words = []
            found.append(words)
            target = False
        elif target:
            target = False
            # The shell runs the backticks in the name of a file too.
            if kept := "".join(mark[0] for mark in _MARKER.finditer(token)):
                words.append(kept)
        else:
            words.append(token)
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


def _takes_the_next_word(wrapper: str, option: str) -> bool:
    """Say whether the value of a wrapper's option is the word after it."""
    if option in _WRAPPERS[wrapper][0]:
        return True
    # A group such as `-iu`. After its first `u` comes the name that is unset.
    if wrapper != "env" or option.startswith("--"):
        return False
    return option.find("u") == len(option) - 1


def _leaves_unread(wrapper: str, option: str) -> bool:
    """Say whether an option of a wrapper keeps what follows it from being read.

    `command -v` only looks a program up, and `env -C` runs it in a folder that
    is not followed.
    """
    short = "" if option.startswith("--") else option[1:]
    if wrapper == "command":
        return bool(set("vV") & set(short))
    if wrapper != "env":
        return False
    chdir = option == "--chdir" or option.startswith("--chdir=")
    return chdir or "C" in short.partition("u")[0]


def _after_wrapper(words: list[str], at: int, wrapper: str) -> int | None:
    """Give where the command a wrapper runs starts; None when it is left unread.

    `at` is the word after the wrapper's own name.
    """
    while at < len(words) and words[at].startswith("-"):
        if _leaves_unread(wrapper, words[at]):
            return None
        at += 2 if _takes_the_next_word(wrapper, words[at]) else 1
    return at + _WRAPPERS[wrapper][1]


def _unwrapped(words: list[str]) -> list[str]:
    """Drop what comes before the program a command runs.

    A wrapper whose command is left unread is dropped alone, so that its option
    is taken for the program.
    """
    at, before = 0, _BEFORE | _BEFORE_TOO
    while at < len(words):
        if _ASSIGNMENT.match(words[at]) or words[at] in before:
            at += 1
            continue
        last = words[at].rpartition("/")[2]
        wrapper = last if last in _KNOWN_BY_PATH else words[at]
        if wrapper not in _WRAPPERS:
            break
        after = _after_wrapper(words, at + 1, wrapper)
        if after is None:
            return words[at + 1 :]
        at = after
    return words[at:]


def _joined(folder: str, more: str) -> str:
    return more if more.startswith(("/", "~")) or not folder else f"{folder}/{more}"


def _closing_backtick(line: str, at: int) -> int | None:
    """Give where the first backtick from `at` with no backslash before it is."""
    while at < len(line):
        if line[at] == "`":
            return at
        at += 2 if line[at] == "\\" else 1
    return None


def _without_comments(text: str) -> str:
    """Take the comments out of what a pair of backticks holds."""
    kept: list[str] = []
    quote, fresh, at = "", True, 0
    while at < len(text):
        char, end = text[at], at + 1
        if char == "\\" and quote != "'":
            end, fresh = at + 2, False
        elif quote:
            quote = "" if char == quote else quote
        elif char == "#" and fresh:
            stop = text.find("\n", at)
            at = len(text) if stop < 0 else stop
            continue
        else:
            quote = char if char in "'\"" else ""
            fresh = char in _BEFORE_A_COMMENT
        kept.append(text[at:end])
        at = end
    return "".join(kept)


def _past_single_quotes(line: str, at: int, escapes: bool) -> int:
    """Give where the line goes on after the single quote that closes from `at`."""
    while at < len(line) and line[at] != "'":
        at += 2 if escapes and line[at] == "\\" else 1
    return at + 1


def _matched(line: str) -> dict[int, int]:
    """Give where each parenthesis of a line closes, by where it opens."""
    open_at: list[int] = []
    closes: dict[int, int] = {}
    for at, char in enumerate(line):
        if char == "(":
            open_at.append(at)
        elif char == ")" and open_at:
            closes[open_at.pop()] = at
    return closes


def _is_arithmetic(line: str, at: int, closes: dict[int, int]) -> bool:
    """Say whether the `((` whose inside starts at `at` ends in `))`."""
    close = closes.get(at - 1)
    return close is not None and line.startswith(")", close + 1)


def _delimiter(line: str, at: int) -> tuple[str, bool, int]:
    """Read the delimiter of a here-document from `at`, whole.

    Give the word with its quotes and backslashes taken off, whether it had any,
    and where the line goes on.
    """
    word, quoted = "", False
    while line.startswith((" ", "\t"), at):
        at += 1
    while at < len(line) and line[at] not in _BEFORE_A_COMMENT:
        if line[at] in "'\"":
            close = line.find(line[at], at + 1)
            close = len(line) if close < 0 else close
            word, quoted, at = word + line[at + 1 : close], True, close + 1
        elif line[at] == "\\":
            word, quoted, at = word + line[at + 1 : at + 2], True, at + 2
        elif line[at] == "`":  # the pair is part of the word, spaces and all
            tick = _closing_backtick(line, at + 1)
            tick = len(line) if tick is None else tick
            word, at = word + line[at : tick + 1], tick + 1
        else:
            word, at = word + line[at], at + 1
    return word, quoted, at


class _Open(NamedTuple):
    """One thing that is open where `_marked` reads."""

    # What closes it. "" is the line itself, ")" a `$(...)` and "))" arithmetic.
    closer: str
    around: str  # the closer of the innermost one, itself included, not a `${`
    depth: int = 0  # the parentheses open inside it


def _inside_readings(opened: list[_Open], inside: str) -> tuple[str, ...]:
    """Give what a shell may run for the backticks that hold `inside`.

    Where the pair is decides it. In a `${...}` between double quotes or in
    arithmetic, double quotes there included, shells differ over `\\"`, so both
    readings are given.
    """
    plain = _ESCAPED_IN_BACKTICKS.sub(r"\1", inside)
    quoted = _ESCAPED_IN_QUOTED_BACKTICKS.sub(r"\1", inside)
    closer, around, _ = opened[-1]
    if closer == '"':
        under = opened[-2]
        differ = under.closer == "))" or (
            under.closer == "}" and under.around in ('"', "))")
        )
        only = quoted
    else:
        differ = around in ('"', "))")
        only = plain
    if differ and quoted != plain:
        return (plain, quoted)
    return (only,)


def _marked(command: str) -> tuple[str, tuple[str, ...]]:
    """Mark each pair of backticks the shell runs, following its quoting.

    Give the line to read, with a marker before the opening backtick of each pair
    and without the comments inside one, and the command each marker stands for.
    A pair that shells read in two ways has a marker for each.
    """
    line = command.translate(_MARKER_ENDS)
    read: list[str] = []
    kept: list[str] = []
    opened = [_Open("", "")]  # the line itself, then what is open in it
    closes = _matched(line)
    bodies: list[tuple[str, bool, bool]] = []  # delimiter, quoted, `<<-`
    fresh, at = True, 0  # whether a `#` here would start a comment
    while at < len(line):
        closer, around, depth = opened[-1]
        code = closer in ("", ")")
        quotes = code or (closer == "}" and opened[-2].closer != '"')
        char, end, after = line[at], at + 1, False
        if char == "\\":
            end = at + 2
        elif char == "`":
            close = _closing_backtick(line, at + 1)
            inside = line[at + 1 : close]
            for reading in _inside_readings(opened, inside):
                read.append(f"\x01{len(kept)}\x02")
                kept.append(reading)
            read.append("`")
            if close is None:
                read.append(inside)
                break
            read.append(_without_comments(inside) + "`")
            fresh, at = False, close + 1
            continue
        elif line.startswith("$$", at):
            end = at + 2
        elif line.startswith("$((", at) and _is_arithmetic(line, at + 3, closes):
            opened.append(_Open("))", "))"))
            end = at + 3
        elif line.startswith("$(", at):
            opened.append(_Open(")", ")"))
            end, after = at + 2, True
        elif line.startswith("${", at):
            opened.append(_Open("}", around))
            end = at + 2
        elif quotes and line.startswith("$'", at):
            end = _past_single_quotes(line, at + 2, escapes=True)
        elif quotes and char == "'":
            end = _past_single_quotes(line, at + 1, escapes=False)
        elif char == '"' and closer == '"':
            opened.pop()
        elif char == '"':
            opened.append(_Open('"', '"'))
        elif char == "}" and closer == "}":
            opened.pop()
        elif closer == "))" and char in "()":
            if char == "(":
                opened[-1] = _Open(closer, around, depth + 1)
            elif depth:
                opened[-1] = _Open(closer, around, depth - 1)
            else:
                opened.pop()
                end = at + 2
        elif not code:
            pass
        elif char == "#" and fresh:
            stop = line.find("\n", at)
            end = len(line) if stop < 0 else stop
        elif line.startswith("<<<", at):
            end, after = at + 3, True
        elif line.startswith("<<", at):
            tabs = line.startswith("-", at + 2)
            word, quoted, end = _delimiter(line, at + 2 + tabs)
            bodies.append((word, quoted, tabs))
        elif line.startswith("((", at) and _is_arithmetic(line, at + 2, closes):
            opened.append(_Open("))", "))"))
            end = at + 2
        elif char == "\n":
            for body in bodies:
                end = _body(line, end, *body)
            bodies, after = [], True
        elif char == "(":
            opened[-1] = _Open(closer, around, depth + 1)
            after = True
        elif char == ")" and depth:
            opened[-1] = _Open(closer, around, depth - 1)
            after = True
        elif char == ")" and closer:
            opened.pop()
        else:
            after = char in _BEFORE_A_COMMENT
        read.append(line[at:end])
        fresh, at = after, end
    return "".join(read), tuple(kept)


def parts(command: str, folder: str = "") -> tuple[Part, ...]:
    """Give each command in a line, with the folder it runs in.

    That includes the commands inside its `$(...)` and its backticks.
    """
    line, kept = _marked(command)
    return _read(line, folder, kept)


def _read(line: str, folder: str, kept: tuple[str, ...]) -> tuple[Part, ...]:
    """Give the commands of a marked line, and those kept for its markers."""
    found: list[Part] = []
    outside: list[str] = []  # the folder each open subshell goes back to
    for words in _commands(_as_read(line)):
        if isinstance(words, str):
            if words == "(":
                outside.append(folder)
            elif outside:
                folder = outside.pop()
            continue
        for word in words:
            inside = _substituted(word)
            for inner in inside:
                found.extend(_read(inner, folder, kept))
            # A marker inside a `$(...)` has been read with it, just above.
            done = {number for inner in inside for number in _MARKER.findall(inner)}
            for number in _MARKER.findall(word):
                if number not in done:
                    found.extend(parts(kept[int(number)], folder))
        # A word that held only markers is the file a redirection names.
        words = _unwrapped(
            [
                bare
                for word in words
                if (bare := _MARKER.sub("", word)) or not _MARKER.search(word)
            ]
        )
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
        found = _part_push(words)
        if found:
            return found[0]
    return None


def _part_push(words: list[str]) -> tuple[str, int] | None:
    """Give the `-C` folder and the place of `push` when these words are a push."""
    start = 0
    while start < len(words) and _ASSIGNMENT.match(words[start]):
        start += 1
    if words[start : start + 1] != ["git"]:
        return None
    folder = ""
    at = start + 1
    while at < len(words) and words[at].startswith("-"):
        if words[at] == "-C" and at + 1 < len(words):
            folder = words[at + 1]
            at += 2
        elif words[at] in _GIT_OPTIONS_WITH_A_VALUE:
            at += 2
        else:
            at += 1
    if at < len(words) and words[at] == "push":
        return folder, at
    return None


def _read_every(command: str, folder: str, found: Sequence[ReadPush]) -> bool:
    """Say whether `found` holds every push `push_folder`'s `folder` could stand for.

    That is each part of its splitting that is a push with this `-C`, matched by
    the place of its `push` word. A part it cannot read as words counts when it
    looks like such a push, so that its answer is kept when in doubt.
    """
    places = sorted(push.at for push in found if push.dash_c == folder)
    cuts = [(cut.start(), cut.end()) for cut in _SEPARATORS.finditer(command)]
    starts = [0, *(end for _, end in cuts)]
    ends = [*(start for start, _ in cuts), len(command)]
    for start, end in zip(starts, ends, strict=True):
        part = command[start:end]
        try:
            words = shlex.split(part)
        except ValueError:
            words = [word.strip("\"'") for word in part.split()]
        push = _part_push(words)
        if push is None or push[0] != folder:
            continue
        # Only the first push read in the part can be the part's own.
        first = bisect_left(places, start)
        if first == len(places) or places[first] >= end:
            return False
        try:
            before = shlex.split(command[start : places[first]])
        except ValueError:
            return False
        if before != words[: push[1]]:
            return False
    return True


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


# What `push_folders` reads a line by beside `push_folder`. It finds commands as
# `parts` does, and keeps what is quoted, so that text is not taken for one.
_SHELLS = frozenset({"bash", "sh", "zsh"})
_ARRAY = re.compile(r"[A-Za-z_]\w*(\[[^]]*\])?\+?=")
_ENDS_A_WORD = frozenset(" \t\r\n;&|()<>")
# The operators after which a push can still be plain.
_PLAIN_AFTER = frozenset({"&&", "||", ";", "|", "\n"})
# How many characters the second reading may read, the ones it reads again
# included, before it gives the line up. Without a bound, each `$((` that turns
# out to be no arithmetic doubles the time the one inside it takes.
_MOST_READ = 200_000
_SUBSTITUTION = re.compile(r"\$\(")
# What can follow a `$` that the shell expands, in `sh`, bash or zsh. A `$'...'`
# and a `$"..."` are only ways of quoting.
_AFTER_A_DOLLAR = re.compile(r"[A-Za-z0-9_{(\[@*#?$!=~^+-]")
# Between double quotes: an escaped character, or what the shell expands.
_IN_DOUBLE_QUOTES = re.compile(rf"\\.|(\$(?={_AFTER_A_DOLLAR.pattern})|`)", re.DOTALL)
# What can come before a `cd` that still moves the shell that reads the line.
_KEEPS_THE_SHELL = frozenset(
    {"!", "{", "builtin", "command", "do", "elif", "else", "if"}
    | {"then", "time", "until", "while"}
)
# What opens a command that holds others, and the word that closes it.
_OPENS = {
    "{": "}",
    "if": "fi",
    "while": "done",
    "until": "done",
    "for": "done",
    "select": "done",
    "case": "esac",
}
# The words a reserved word can come right after.
_BEFORE_A_KEYWORD = frozenset(
    {"!", "{", "}", "if", "then", "elif", "else", "fi", "while", "until"}
    | {"do", "done", "esac", "time", "function"}
)
# The `)` that makes a `(` after a name the start of a function.
_CLOSES_AT_ONCE = re.compile(r"[ \t]*\)")
# The operators that a new line can follow without ending anything.
_GOES_ON = frozenset({"&&", "||", "|", "()"})
# The git commands that can make a commit and can also be stopped.
_STOPPABLE = frozenset({"merge", "rebase", "cherry-pick", "revert", "am"})
# Options of `git subtree` that take the word after them.
_SUBTREE_VALUES = frozenset(
    {"-P", "--prefix", "-m", "--message", "-b", "--branch", "--onto", "--annotate"}
)


class Folder(NamedTuple):
    """Where a command of a line runs."""

    path: str  # as `cd` and `git -C` add up, or "" for where the line is run
    known: bool  # False when it cannot be worked out from the line


class CommittedPush(NamedTuple):
    """A push of a line, and the commands before it that can make a commit."""

    folder: Folder
    commits: tuple[Folder, ...]  # where each of them runs, in order


class Switch(NamedTuple):
    """A `git switch` or `git checkout` of a line, and where it runs."""

    command: str  # as the line has it
    folder: Folder


class ReadPush(NamedTuple):
    """One push as the second reading finds it, and where it runs."""

    dash_c: str  # of its own last `git -C`, or ""
    plain: bool  # nothing but variable assignments comes before its `git`
    words: tuple[str, ...]  # what comes after `push`
    folder: str  # what each `cd` before it and each `git -C` of its own add up to
    written: str  # as the last `cd`, `pushd`, `popd` or `git -C` wrote it
    unknown: bool  # the folder cannot be worked out
    moved: bool  # a `cd`, `pushd` or `popd` changed where it runs
    at: int  # where its `push` word starts in the line as given
    fed: bool = False  # `xargs` runs it, and adds words that are not on the line
    # The first word after `push` that holds a variable or a command substitution
    # the shell would expand, or "". A pair of backticks is given whole.
    expansion: str = ""
    # The first switch of each folder that comes before it on the line.
    switches: tuple[Switch, ...] = ()


class _Where(NamedTuple):
    """Where the next command of a line runs."""

    folder: str = ""
    written: str = ""
    unknown: bool = False
    moved: bool = False


@dataclass
class _Command:
    """One command of a line, while it is being read."""

    plain: bool
    words: list[str] = field(default_factory=list)
    starts: list[int] = field(default_factory=list)  # where each word starts
    stdin: object = None  # the here-document it is given to read, if any
    where: _Where = _Where()  # where it runs, once it has been read
    starting: bool = True  # a reserved word can come next
    # What each word that the shell expands holds, by its place in `words`.
    expansions: dict[int, str] = field(default_factory=dict)


class _Heredoc(NamedTuple):
    command: _Command  # the one it is written on
    end: str
    quoted: bool
    tabs: bool  # written with `<<-`


class _TooMuch(Exception):
    """A line that takes too much reading.

    It is no `ValueError`, so that trying a `((` as arithmetic does not catch it.
    """


@dataclass
class _Reading:
    """What the second reading of one line has found, and how much it may still do."""

    # Read all a line runs, so the backticks and what a here-document expands
    # too, which `push_folders` does not.
    everything: bool = False
    # Whether the `)` that ends a pattern of a `case` is told from other ones.
    patterns: bool = True
    pushes: list[ReadPush] = field(default_factory=list)
    where: _Where = _Where()
    offset: int = 0  # where the script being read starts in the line as given
    # Where each backslash and line break passed over starts in the line as
    # given. One read twice is there twice.
    passed: list[int] = field(default_factory=list)
    commits: list[Folder] = field(default_factory=list)
    switches: tuple[Switch, ...] = ()
    committed: list[CommittedPush] = field(default_factory=list)
    left: int = field(default_factory=lambda: _MOST_READ)

    def spend(self, characters: int) -> None:
        """Count characters as read.

        Raises:
            _TooMuch: there are too many.
        """
        self.left -= characters
        if self.left < 0:
            raise _TooMuch

    def note_passed(self, line: str, start: int, end: int) -> None:
        """Note each backslash and line break from `start` to `end` of `line`.

        Only for a stretch that holds them as something passed over.
        """
        while (start := line.find("\\\n", start, end)) >= 0:
            self.passed.append(self.offset + start)
            start += 2


@dataclass
class _Scope:
    """What the folder goes back to inside a script, or one command of it."""

    closer: str  # ")", the word that closes it, or "" for the script
    back: _Where | None  # where the line goes on after it, when not where it led
    listed: _Where  # where the `&&` and `||` list being read started
    pipeline: _Where  # where the pipeline being read started
    piped: bool = False
    pattern: bool = False  # a pattern of a `case` is being read


class _Saved(NamedTuple):
    """All that the commands inside a pair of backticks are not to change."""

    where: _Where
    stack: tuple[_Scope, ...]
    subshells: int
    body: bool


@dataclass
class _Scopes:
    """The commands of one script that are open, and what each goes back to."""

    reading: _Reading
    stack: list[_Scope] = field(default_factory=list)
    subshells: int = 0
    body: bool = False  # the body of a function comes next

    def __post_init__(self) -> None:
        where = self.reading.where
        self.stack.append(_Scope("", None, where, where))

    def save(self) -> _Saved:
        """Keep where the reading is, and what is open."""
        stack = tuple(replace(scope) for scope in self.stack)
        return _Saved(self.reading.where, stack, self.subshells, self.body)

    def restore(self, saved: _Saved) -> None:
        """Put back what `save` kept."""
        self.reading.where, stack, self.subshells, self.body = saved
        self.stack = list(stack)

    def open(self, closer: str) -> None:
        """Open a subshell, or a command that holds others."""
        where = self.reading.where
        # A `cd` in a subshell or in the body of a function ends with it.
        back = where if closer == ")" or self.body else None
        pattern = closer == "esac" and self.reading.patterns
        scope = _Scope(closer, back, where, where, pattern=pattern)
        self.stack.append(scope)
        self.subshells += closer == ")"
        self.body = False

    def close(self) -> None:
        """Close the innermost one."""
        scope = self.stack.pop()
        self.subshells -= scope.closer == ")"
        if scope.back is not None:
            self.reading.where = scope.back

    def close_subshell(self) -> None:
        """Close the innermost subshell, and what was left open in it."""
        while self.stack[-1].closer != ")":
            self.close()
        self.close()

    def take(self, command: _Command, word: str, quoted: bool) -> None:
        """Open or close what `word`, the next one of `command`, does."""
        # `case x in esac` closes where no other reserved word could come.
        if not (command.starting or (word == "esac" and command.words[-1:] == ["in"])):
            return
        if command.words == ["function"]:  # the name, so the body is next
            self.body = True
            return
        keyword = "" if quoted else word
        if keyword in _OPENS:
            self.open(_OPENS[keyword])
        else:
            self.body = self.body and keyword == "function"
            if keyword and keyword == self.stack[-1].closer:
                self.close()
        command.starting = keyword in _BEFORE_A_KEYWORD

    def ended(self, operator: str) -> None:
        """Put the folder back as `operator`, which ended a command, does."""
        scope = self.stack[-1]
        if operator == "|" and scope.pattern:  # between two patterns, no pipe
            return
        if operator == "|":  # each command of a pipeline has a shell of its own
            self.reading.where, scope.piped = scope.pipeline, True
            return
        if operator == "&":  # the whole list ran in the background
            self.reading.where = scope.listed
        elif scope.piped:
            self.reading.where = scope.pipeline
        scope.pipeline, scope.piped = self.reading.where, False
        if operator in (";", "\n", "&"):
            scope.listed = self.reading.where


def _next(line: str, at: int, reading: _Reading) -> int:
    """Give where the line goes on at `at`, counting a step of the reading."""
    after = _continued(line, at)
    reading.spend(1 + after - at)
    reading.note_passed(line, at, after)
    return after


def _reads_its_input(words: list[str]) -> bool:
    """Say whether a command is a shell that reads its script from its input."""
    words = _unwrapped(words)
    if not words or words[0] not in _SHELLS:
        return False
    at = 1
    while at < len(words) and words[at].startswith(("-", "+")):
        word = words[at]
        if word in ("-", "--"):
            at += 1
            break
        short = not word.startswith("--")
        if short and "c" in word:
            return False
        if short and "s" in word:
            return True
        takes_a_value = word in ("--rcfile", "--init-file")
        at += 2 if takes_a_value or (short and word[-1] in "oO") else 1
    return at >= len(words)


def _to(where: _Where, target: str) -> _Where:
    """Give where a `cd` or a `git -C` to `target` leads from `where`."""
    if not target:  # neither the shell nor git moves for an empty one
        return where
    relative = not target.startswith(("/", "~"))
    unknown = "$" in target or "`" in target or (where.unknown and relative)
    return where._replace(
        folder=_joined(where.folder, target), written=target, unknown=unknown
    )


def _in_this_shell(words: list[str]) -> list[str]:
    """Drop what comes before a command that the shell runs itself."""
    at = 2 if words[:1] == ["function"] else 0  # `function f { cd a`
    while at < len(words) and (
        words[at] in _KEEPS_THE_SHELL or _ASSIGNMENT.match(words[at])
    ):
        at += 1
    return words[at:]


def _operand(words: list[str]) -> str | None:
    """Give the folder a `cd` or `pushd` names, past its options."""
    at = 1
    while at < len(words) and words[at].startswith("-") and words[at] != "-":
        at += 1
        if words[at - 1] == "--":
            break
    return words[at] if at < len(words) else None


def _move(words: list[str], where: _Where) -> _Where:
    """Give where the commands after this one run."""
    words = _in_this_shell(words)
    if not words or words[0] not in ("cd", "pushd", "popd"):
        return where
    name, target = words[0], _operand(words)
    if name == "cd":
        target = "~" if target is None else target
        if not target:
            return where
        moved = _to(where, target)
        return moved._replace(unknown=moved.unknown or target == "-", moved=True)
    # What `pushd` and `popd` leave depends on a stack that is not followed.
    if name == "popd" or target is None:
        return where._replace(written=name, unknown=True, moved=True)
    return _to(where, target)._replace(unknown=True, moved=True)


def _subtree_verb(words: list[str]) -> str:
    """Give what `git subtree` is asked to do, from the words after `subtree`."""
    left = iter(words)
    for word in left:
        if word in _SUBTREE_VALUES:
            next(left, "")
        elif not word.startswith("-"):
            return word
    return ""


def _can_commit(name: str, rest: list[str]) -> bool:
    """Say whether this git command can make a commit, whether or not it would."""
    if name == "pull":
        return not ("--ff-only" in rest and set(rest) <= {"--ff-only", "-q", "--quiet"})
    if name in _STOPPABLE:
        return rest not in (["--abort"], ["--quit"])
    if name == "subtree":
        return _subtree_verb(rest) in ("add", "merge", "pull", "split")
    return name in ("commit", "commit-tree")


def _add_push(command: _Command, reading: _Reading) -> None:
    """Add the push a command is, and note it when it can make a commit."""
    words = _unwrapped(command.words)
    if not words or words[0] != "git":
        return
    skipped = len(command.words) - len(words)
    dash_c, where, at = "", reading.where, 1
    while at < len(words) and words[at].startswith("-"):
        if words[at] == "-C" and at + 1 < len(words):
            dash_c = words[at + 1]
            where = _to(where, dash_c)
        at += 2 if words[at] in ("-C", *_GIT_OPTIONS_WITH_A_VALUE) else 1
    folder = Folder(where.folder, not where.unknown)
    if (
        reading.everything
        and at < len(words)
        and _can_commit(words[at], words[at + 1 :])
    ):
        reading.commits.append(folder)
    if at < len(words) and words[at] in ("switch", "checkout"):
        _add_switch(words, at, folder, reading)
    if at < len(words) and words[at] == "push":
        if reading.commits:
            reading.spend(len(reading.commits))
            reading.committed.append(CommittedPush(folder, tuple(reading.commits)))
        before = command.words[:skipped]
        plain = command.plain and all(_ASSIGNMENT.match(word) for word in before)
        push = ReadPush(
            dash_c,
            plain,
            tuple(words[at + 1 :]),
            folder=where.folder,
            written=where.written,
            unknown=where.unknown,
            moved=where.moved,
            at=command.starts[skipped + at],
            fed="xargs" in before,
            expansion=next(
                (
                    named
                    for place, named in sorted(command.expansions.items())
                    if place > skipped + at
                ),
                "",
            ),
            switches=reading.switches,
        )
        reading.pushes.append(push)


def _add_switch(words: list[str], at: int, folder: Folder, reading: _Reading) -> None:
    """Note a switch, unless one of the same folder has been noted."""
    # A repository named by these is not followed, so where it is cannot be told.
    if any(w.startswith(("--git-dir", "--work-tree")) for w in words[1:at]):
        folder = Folder(folder.path, False)
    if all(switch.folder != folder for switch in reading.switches):
        reading.switches += (Switch(" ".join(words), folder),)


def _end_command(command: _Command, reading: _Reading) -> None:
    """Take in what a command that has been read does: push, or move."""
    command.where = reading.where
    _add_push(command, reading)
    where = _move(command.words, reading.where)
    if reading.everything and where != reading.where:
        # A long run of `cd` adds up to a long path, joined again each time.
        reading.spend(len(where.folder))
    reading.where = where


def _takes_a_folder(words: list[str], reading: _Reading) -> bool:
    """Say whether the word after these is the folder of a `cd` or a `git -C`."""
    if not words or words[-1] not in ("cd", "pushd", "--", "-L", "-P", "-C"):
        return False
    reading.spend(len(words))
    if words[-1] == "-C":
        return _unwrapped(words)[:1] == ["git"]
    return _in_this_shell(words)[:1] in (["cd"], ["pushd"])


def _read_commands(
    line: str, at: int, reading: _Reading, closer: str, nested: bool
) -> int:
    """Add the pushes of the commands from `at`, and give where they end.

    `closer` is ")" inside a `$(...)` and "" for a whole script. What takes too
    long to read stops the reading with `_TooMuch`.

    Raises:
        ValueError: it cannot be read.
    """
    outer = reading.where  # where a `cd` in here goes back to
    scopes = _Scopes(reading)
    joined = ""  # the operator that came last
    command = _Command(plain=not nested)
    heredocs: list[_Heredoc] = []
    redirect, descriptor = "", ""
    # The pair of backticks the reading is inside: where it closes, and what to
    # put back after it, for the shell runs what it holds in a subshell.
    pair: tuple[int, _Saved] | None = None
    ticks: list[int] = []  # the backticks of a word that were not read with it
    while (at := _next(line, at, reading)) < len(line):
        if line[at] in " \t\r":
            at += 1
            continue
        if line[at] == "#":
            stop = line.find("\n", at)
            stop = len(line) if stop < 0 else stop
            reading.spend(stop - at)
            at = stop
            continue
        if line.startswith("((", at):
            after = _past_arithmetic(line, at + 2, reading)
            if after is not None:
                at = after
                continue
        operator, end = _operator(line, at)
        if operator:  # one can be written over continued lines
            reading.note_passed(line, at, end)
        if operator in ("<(", ">("):
            command.words.append(operator)
            command.starts.append(reading.offset + at)
            at = _read_commands(line, end, reading, ")", True)
        elif operator.startswith(("<", ">", "&>")):
            if command.plain:
                reading.spend(len(command.words))
                command.plain = not all(map(_ASSIGNMENT.match, command.words))
            redirect, at = operator, end
        elif operator:
            _end_command(command, reading)
            if pair is not None and at > pair[0]:
                scopes.restore(pair[1])
                pair = None
            # `|&` is a pipe, and a new line after an operator that goes on
            # ends nothing.
            goes_on = not command.words and (
                (operator == "&" and joined == "|")
                or (operator == "\n" and joined in _GOES_ON)
            )
            if operator == "(" and scopes.stack[-1].pattern:
                pass  # the one a pattern of a `case` can start with
            elif operator == "(":
                closes = _CLOSES_AT_ONCE.match(line, end)
                if closes and command.words:  # `f()` starts a function
                    scopes.body, operator, end = True, "()", closes.end()
                else:
                    scopes.open(")")
            elif (
                operator == ")"
                and scopes.stack[-1].closer == "esac"
                and reading.patterns
            ):
                scopes.stack[-1].pattern = False  # it ends a pattern of a `case`
            elif operator == ")" and scopes.subshells:
                scopes.close_subshell()
            elif operator == ")" and closer:
                if heredocs:
                    raise ValueError("a here-document with no body")
                reading.where = outer
                return end
            elif operator != ")" and not goes_on:
                scopes.ended(operator)
                # `;;`, `;&` and `;|` end an arm of a `case`: a pattern is next.
                if operator == ";" and line.startswith((";", "&", "|"), end):
                    arm = scopes.stack[-1]
                    arm.pattern = arm.closer == "esac" and reading.patterns
            if operator == "\n":
                for heredoc in heredocs:
                    start, end = end, _body(line, end, *heredoc[1:])
                    reading.spend(end - start)
                    reader = heredoc.command
                    shell = reader.stdin is heredoc and _reads_its_input(reader.words)
                    # It runs where its command does, and a `cd` ends with it.
                    here, reading.where = reading.where, reader.where
                    if shell:
                        rows = line[start:end].removesuffix("\n").split("\n")
                        if rows[-1].lstrip("\t") == heredoc.end:
                            rows.pop()
                        offset = reading.offset
                        reading.offset = offset + start
                        _read_commands("\n".join(rows), 0, reading, "", nested)
                        reading.offset = offset
                    elif reading.everything and not heredoc.quoted:
                        _read_body(line[start:end], reading)
                    reading.where = here
                heredocs = []
            joined = joined if goes_on else operator
            command = _Command(plain=not nested and operator in _PLAIN_AFTER)
            redirect, at = "", end
        else:
            start = reading.offset + at
            whole = (
                not redirect
                and not reading.everything
                and _takes_a_folder(command.words, reading)
                # Inside a pair, the next backtick closes it and starts none.
                and (pair is None or start - reading.offset > pair[0])
            )
            word, quoted, at, expanded = _read_word(line, at, reading, whole, ticks)
            for tick in ticks:
                if pair is not None and tick <= pair[0]:
                    continue  # it closes the pair
                close = _closing_backtick(line, tick + 1)
                if close is not None:
                    # One not yet put back still says what was there before.
                    pair = (close, pair[1] if pair else scopes.save())
            ticks.clear()
            if (
                not quoted
                and _DESCRIPTOR.fullmatch(word)
                and line.startswith(("<", ">"), at)
            ):
                descriptor = word
                continue
            if not redirect:
                scopes.take(command, word, quoted)
                if expanded:
                    command.expansions[len(command.words)] = expanded
                command.words.append(word)
                command.starts.append(start)
                continue
            if redirect.startswith("<") and descriptor in ("", "0"):
                command.stdin = None
            if redirect in ("<<", "<<-"):
                heredocs.append(_Heredoc(command, word, quoted, redirect == "<<-"))
                if descriptor in ("", "0"):
                    command.stdin = heredocs[-1]
            redirect, descriptor = "", ""
    if closer:
        raise ValueError("a `$(` that is not closed")
    _end_command(command, reading)
    reading.where = outer
    return at


def _read_word(
    line: str, at: int, reading: _Reading, whole_backticks: bool, ticks: list[int]
) -> tuple[str, bool, int, str]:
    """Give the word at `at`, whether any of it is quoted, and where it ends.

    Give too what of it the shell expands: the first pair of backticks, or the
    whole word when a `$` comes first, or "" when it expands nothing.

    With `whole_backticks`, a pair of backticks is part of the word, spaces and
    all, and nothing inside it is read. The place of each backtick that is taken
    as a character of the word, so that what follows it is read as commands, is
    added to `ticks`.
    """
    text, quoted = "", False
    dollar, backticks = False, ""
    while (at := _next(line, at, reading)) < len(line):
        char = line[at]
        if char == "`" and not (dollar or backticks):
            close = _closing_backtick(line, at + 1)
            backticks = "" if close is None else line[at : close + 1]
        if char == "(" and not quoted and _ARRAY.fullmatch(text):
            end = _read_enclosed(line, at + 1, reading, ")", comments=True)
            text, at = text + line[at:end], end
        elif char in _ENDS_A_WORD:
            break
        elif (
            char == "`"
            and whole_backticks
            and (close := _closing_backtick(line, at + 1)) is not None
        ):
            reading.spend(close - at)
            text, at = text + line[at : close + 1], close + 1
        elif char == "'":
            end = line.index("'", at + 1)
            reading.spend(end - at)
            text, quoted, at = text + line[at + 1 : end], True, end + 1
        elif char == '"':
            start = at
            inside, at = _read_double_quoted(line, at + 1, reading)
            text, quoted = text + inside, True
            held = line[start:at].replace("\\\n", "")
            if not backticks:
                dollar = dollar or any(m[1] for m in _IN_DOUBLE_QUOTES.finditer(held))
        elif char == "\\":
            text, quoted, at = text + line[at + 1 : at + 2], True, at + 2
        elif char == "$":
            if not backticks:
                after = _continued(line, at + 1)
                dollar = dollar or bool(_AFTER_A_DOLLAR.match(line, after))
            end = _read_expansion(line, at, reading, in_quotes=False)
            text, at = text + line[at:end], end
        elif char == "`" and reading.everything:
            end = _read_backticks(line, at, reading, in_quotes=False)
            text, at = text + line[at:end], end
        else:
            if char == "`":
                ticks.append(at)
            text, at = text + char, at + 1
    return text, quoted, at, backticks or (text if dollar else "")


def _read_double_quoted(line: str, at: int, reading: _Reading) -> tuple[str, int]:
    """Give what double quotes hold from `at`, and where the line goes on.

    Raises:
        ValueError: the quote is not closed.
    """
    text = ""
    while (at := _next(line, at, reading)) < len(line):
        if line[at] == '"':
            return text, at + 1
        if line[at] == "\\":
            pair = line[at : at + 2]
            text += pair[1:] if pair[1:] in ("$", "`", '"', "\\") else pair
            at += 2
        elif line[at] == "$":
            end = _read_expansion(line, at, reading, in_quotes=True)
            text, at = text + line[at:end], end
        elif line[at] == "`" and reading.everything:
            end = _read_backticks(line, at, reading, in_quotes=True)
            text, at = text + line[at:end], end
        else:
            text, at = text + line[at], at + 1
    raise ValueError("a double quote that is not closed")


def _read_expansion(line: str, at: int, reading: _Reading, in_quotes: bool) -> int:
    """Give where what the `$` at `at` starts ends, reading what it runs.

    Raises:
        ValueError: a `$'` is not closed.
    """
    opens = _continued(line, at + 1)
    reading.note_passed(line, at + 1, opens)
    char = line[opens : opens + 1]
    if char == "$":
        return opens + 1
    if char == "'" and not in_quotes:
        end = opens + 1
        while end < len(line) and line[end] != "'":
            end += 2 if line[end] == "\\" else 1
        reading.spend(end - opens)
        if end >= len(line):
            raise ValueError("a `$'` that is not closed")
        return end + 1
    if char == "{":
        return _read_enclosed(line, opens + 1, reading, "}", in_quotes=in_quotes)
    if char == "(":
        if line.startswith("(", opens + 1):
            after = _past_arithmetic(line, opens + 2, reading)
            if after is not None:
                return after
        return _read_commands(line, opens + 1, reading, ")", True)
    return at + 1


def _read_backticks(line: str, at: int, reading: _Reading, in_quotes: bool) -> int:
    """Give where the backticks at `at` end, reading what they run.

    Raises:
        ValueError: a backtick is not closed.
    """
    close = _closing_backtick(line, at + 1)
    if close is None:
        raise ValueError("a backtick that is not closed")
    escaped = _ESCAPED_IN_QUOTED_BACKTICKS if in_quotes else _ESCAPED_IN_BACKTICKS
    inside = escaped.sub(r"\1", line[at + 1 : close])
    reading.spend(len(inside))
    _read_commands(inside, 0, reading, "", True)
    return close + 1


def _read_body(body: str, reading: _Reading) -> None:
    """Read what a here-document with a bare delimiter runs as it is expanded."""
    at = 0
    while at < len(body):
        if body[at] == "\\":
            at += 2
        elif body[at] == "$":
            at = _read_expansion(body, at, reading, in_quotes=True)
        elif body[at] == "`":
            at = _read_backticks(body, at, reading, in_quotes=False)
        else:
            at += 1


def _read_enclosed(
    line: str,
    at: int,
    reading: _Reading,
    closer: str,
    *,
    in_quotes: bool = False,
    comments: bool = False,
) -> int:
    """Give where what `closer` ends goes on, when it holds words and no commands.

    Raises:
        ValueError: `closer` never comes.
    """
    depth = 0
    while (at := _next(line, at, reading)) < len(line):
        char = line[at]
        if char == closer and not depth:
            return at + 1
        if char == "\\":
            at += 2
        elif char == "'" and not in_quotes:
            end = line.index("'", at + 1)
            reading.spend(end - at)
            at = end + 1
        elif char == '"':
            at = _read_double_quoted(line, at + 1, reading)[1]
        elif char == "$":
            at = _read_expansion(line, at, reading, in_quotes)
        elif char == "`" and reading.everything:
            at = _read_backticks(line, at, reading, in_quotes)
        elif char == "#" and comments and line[at - 1] in " \t\n(":
            stop = line.find("\n", at)
            stop = len(line) if stop < 0 else stop
            reading.spend(stop - at)
            at = stop
        else:
            if closer == ")":
                depth += {"(": 1, ")": -1}.get(char, 0)
            at += 1
    raise ValueError(f"no closing {closer}")


def _past_arithmetic(line: str, at: int, reading: _Reading) -> int | None:
    """Give where the line goes on after the `((...))` whose inside starts at `at`.

    Return None when it does not end in `))`, so it is two subshells.
    """
    pushed, committed = len(reading.pushes), len(reading.committed)
    commits, where = len(reading.commits), reading.where
    switches, passed = reading.switches, len(reading.passed)
    try:
        end = _read_enclosed(line, at, reading, ")")
    except ValueError:
        end = None
    if end is None or not line.startswith(")", end):
        del reading.pushes[pushed:], reading.committed[committed:]
        # A `#` started no comment here, so a break in one may be noted.
        del reading.commits[commits:], reading.passed[passed:]
        reading.switches = switches
        reading.where = where
        return None
    return end + 1


# The simple forms `single_quoted` reads, outside quotes and `$(...)` included.
# Nothing else is in them: no comment, redirect, here-document, array, subshell,
# arithmetic, subscript, brace, backtick, `$'...'` or line continuation.
_NAME = r"\$(?:[A-Za-z_][A-Za-z0-9_]*|\{[A-Za-z_][A-Za-z0-9_]*\})"
_SIMPLE = re.compile(
    rf"""(?P<single>'[^']*')
    |(?P<double>")
    |(?P<open>\$\()
    |(?P<close>\))
    |(?P<case>(?<![A-Za-z0-9_])case(?![A-Za-z0-9_]))
    |[ \t\n;|]+|&&|\\[^\n]|{_NAME}|[A-Za-z0-9_./:=,@%+~*?-]""",
    re.VERBOSE,
)
_SIMPLE_IN_DOUBLE = re.compile(
    rf"""(?P<double>")|(?P<open>\$\()|\\.|{_NAME}|[^"\\$`]+""", re.DOTALL
)
# A shell may drop these, or read them its own way.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def single_quoted(command: str) -> frozenset[int]:
    """Give where each `$(` in single quotes has its `$`, as the shell reads it.

    Only a line made of simple forms is read: words, quotes, `$name`, `$(...)`
    and `;`, `&&`, `||`, `|` or a new line between commands. Give nothing for
    any other line, so that no `$(` the shell runs is ever given. It does not
    use the reading of `push_folders`, which guesses at the forms left out here.
    """
    if _CONTROL.search(command):
        return frozenset()
    given: list[int] = []
    open_: list[str] = []  # the `"` and `$(` not yet closed, the last one last
    at = 0
    while at < len(command):
        quoted = bool(open_) and open_[-1] == '"'
        token = (_SIMPLE_IN_DOUBLE if quoted else _SIMPLE).match(command, at)
        if token is None:
            return frozenset()
        match token.lastgroup:
            case "single":
                found = _SUBSTITUTION.finditer(command, at, token.end())
                given.extend(match.start() for match in found)
            case "double" if quoted:
                open_.pop()
            case "double":
                open_.append('"')
            case "open":
                open_.append("$(")
            case "close" if open_:
                open_.pop()
            case "close" | "case":  # a `case` pattern's `)` closes no `$(`
                return frozenset()
        at = token.end()
    return frozenset() if open_ else frozenset(given)


class Push(NamedTuple):
    """One thing to look at for the pushes of a line: a folder and the words.

    The folder is where the second reading says the push runs, or the one
    `push_folder` gives.
    """

    folder: str  # as in `ReadPush`, or as `push_folder` gives it
    words: tuple[str, ...] | None  # None when only `push_folder` finds the push
    fed: bool = False  # as in `ReadPush`
    expansion: str = ""  # as in `ReadPush`
    switches: tuple[Switch, ...] = ()  # as in `ReadPush`
    runs_in: Folder | None = None  # where it runs, given when `switches` is
    written: str = ""  # as in `ReadPush`, and "" for `push_folder`'s answer
    unknown: bool = False  # as in `ReadPush`
    moved: bool = False  # as in `ReadPush`
    judged: bool = True  # False when the folder is only to be worked out


class _SecondReading(NamedTuple):
    """What the second reading of a line comes to."""

    pushes: tuple[ReadPush, ...]  # those found before it stopped
    finished: bool  # it read the line to its end
    passed: frozenset[int]  # where each backslash and line break passed over starts


def _second_reading(command: str, patterns: bool) -> _SecondReading:
    """Read a line for its pushes. Never raise."""
    reading = _Reading(patterns=patterns)
    finished = True
    try:
        _read_commands(command, 0, reading, "", False)
    except Exception:  # a fault in this reading must not lose today's answer
        finished = False
    return _SecondReading(tuple(reading.pushes), finished, frozenset(reading.passed))


def read_pushes(command: str, patterns: bool = True) -> tuple[ReadPush, ...]:
    """Give every push of the second reading, a lone plain one included.

    Give nothing for a line it cannot read or that takes too much reading.
    Never raise.
    """
    found = _second_reading(command, patterns)
    return found.pushes if found.finished else ()


# What on a line can name the repository of a push apart from where it runs.
_NAMES_A_REPOSITORY = ("--git-dir", "--work-tree", "GIT_DIR", "GIT_WORK_TREE")


# A backslash and line break whose backslash is not itself escaped, after the
# escaped backslashes before it.
_CONTINUATION = re.compile(r"(?<!\\)((?:\\\\)*)\\\n")
# A `#` that can start a comment.
_MAY_COMMENT = re.compile(r"(?:^|[ \t;&|()])#")


def _without(command: str, places: frozenset[int]) -> str:
    """Take out the backslash and line break at each of `places`."""
    kept: list[str] = []
    at = 0
    for place in sorted(places):
        if command.startswith("\\\n", place):
            kept.append(command[at:place])
            at = place + 2
    return "".join(kept) + command[at:]


def _joined_outside_quotes(command: str) -> str:
    """Take out each backslash line break outside single quotes and comments.

    A simple scan, which a quote in a here-document or a `$'...'` can mislead.
    """
    kept: list[str] = []
    quote, before, at = "", " ", 0  # `before` is the last character kept
    while at < len(command):
        char = command[at]
        if char == "\\" and quote != "'":
            pair = command[at : at + 2]
            if pair != "\\\n":
                kept.append(pair)
                before = char
            at += 2
            continue
        if quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and before in _BEFORE_A_COMMENT:
            end = command.find("\n", at)
            end = len(command) if end < 0 else end
            kept.append(command[at:end])
            at = end
            continue
        kept.append(char)
        before = char
        at += 1
    return "".join(kept)


def _joined_but_comments(command: str) -> str:
    """Take out each backslash line break, but not after what may be a comment."""

    def joined(found: re.Match[str]) -> str:
        start = command.rfind("\n", 0, found.start()) + 1
        line = command[start : found.end() - 2]
        return found[0] if _MAY_COMMENT.search(line) else found[1]

    return _CONTINUATION.sub(joined, command)


def _one_line_forms(command: str) -> tuple[str, ...]:
    """Give each way a line with a continued push may read on one line.

    Where the second reading finds a push, that is the line without the breaks
    it passed over. A line it cannot read to its end does not say which the
    shell drops, so three guesses are given, as no one of them is enough.
    """
    if "\\\n" not in command:
        return ()
    forms: list[str] = []
    for patterns in (True, False):
        found = _second_reading(command, patterns)
        if found.pushes:
            forms.append(_without(command, found.passed))
        if patterns and not found.finished:
            forms += [
                _joined_outside_quotes(command),
                _CONTINUATION.sub(r"\1", command),
                _joined_but_comments(command),
            ]
    return tuple(form for form in dict.fromkeys(forms) if form != command)


def push_folders(command: str) -> tuple[Push, ...]:
    """Give each thing to look at for the pushes of a command line. Never raise.

    Those from the folder `push_folder` gives come first. A push of the second
    reading is judged in the folder the `cd`s before it and its own `git -C` lead
    to. One plain push that nothing moved is not judged from that reading, and is
    given only to have its `git -C` folder worked out. `push_folder`'s answer is
    dropped only when the second reading has read every push it could stand for.
    A line that takes too much reading gets `push_folder`'s answer alone.

    A push written over continued lines is judged as written, and as well as the
    same push written on one line: what each one-line form of the line gets is
    added. So a continued line that takes too much reading gets more than
    `push_folder`'s answer.

    On a line that holds `--git-dir`, `--work-tree`, `GIT_DIR` or
    `GIT_WORK_TREE`, the folder a push runs in need not be its repository. Each
    push is then also judged in its own `git -C` folder, taken from where the
    line is run, whatever `cd` comes before it.

    Each line is read a second time with the `)` of a `case` pattern taken to
    close what is open, and the pushes of folders not yet given are added, with
    any other that a `cd` moved. That reads the line wrongly, but what follows a
    `$(case ...)` is then not plain, and `push_folder`, which splits at the `;`
    of a `case`, may see no push there.
    """
    found = list(_of_line(command))
    for form in _one_line_forms(command):
        found += [push for push in _of_line(form) if push not in found]
    today = push_folder(command)
    return tuple(sorted(found, key=lambda push: push.folder != today))


def _of_line(command: str) -> tuple[Push, ...]:
    """Give what `push_folders` gives for a line, taken as it is written."""
    today = push_folder(command)
    given = _given(command, today, read_pushes(command))
    folders = {push.folder for push in given if push.judged}
    again = _given(command, today, read_pushes(command, patterns=False))
    added = tuple(
        push
        for push in again
        if push not in given and (push.moved or push.folder not in folders)
    )
    return tuple(sorted(given + added, key=lambda push: push.folder != today))


def _given(
    command: str, today: str | None, found: tuple[ReadPush, ...]
) -> tuple[Push, ...]:
    """Put what `push_folder` gives and the pushes of a second reading together."""
    given: list[Push] = []
    unjudged: ReadPush | None = None
    if len(found) == 1 and found[0].plain and not found[0].moved:
        unjudged, found = found[0], ()
        if unjudged.dash_c:
            given.append(_as_push(unjudged)._replace(judged=False))
    given += [_as_push(push) for push in found]
    if any(name in command.replace("\\\n", "") for name in _NAMES_A_REPOSITORY):
        given += [
            _as_push(push)._replace(
                folder=push.dash_c, written="", unknown=False, moved=False
            )
            for push in found
            if push.moved or push.folder != push.dash_c
        ]
    if today is not None and not (
        any(push.dash_c == push.folder == today for push in found)
        or _read_every(command, today, found)
    ):
        # What a dropped push does not say, the one in its place does not either.
        given.insert(0, _as_today(today, unjudged))
    return tuple(sorted(given, key=lambda push: push.folder != today))


def _as_push(read: ReadPush) -> Push:
    """Give one push of the second reading, in the folder it says."""
    runs_in = Folder(read.folder, not read.unknown) if read.switches else None
    return Push(
        read.folder,
        read.words,
        read.fed,
        read.expansion,
        read.switches,
        runs_in,
        written=read.written,
        unknown=read.unknown,
        moved=read.moved,
    )


def _as_today(folder: str, read: ReadPush | None) -> Push:
    """Give `push_folder`'s answer, with what the one push not judged says of it.

    Its words are that push's only when both have the same `git -C`.
    """
    if read is None:
        return Push(folder, None)
    said = _as_push(read)
    words = said.words if read.dash_c == folder else None
    fed = said.fed and words is not None
    return Push(folder, words, fed, said.expansion, said.switches, said.runs_in)


def commits_before_push(command: str) -> tuple[CommittedPush, ...]:
    """Give each push of a line that a command which can make a commit comes before.

    A line that cannot be read to its end gives what was found up to there.
    Never raise.
    """
    reading = _Reading(everything=True)
    try:
        _read_commands(command, 0, reading, "", False)
    except Exception:  # what was found before the fault still counts
        pass
    return tuple(reading.committed)


# Options of `git push` that take the word after them.
_PUSH_VALUES = (
    *("-o", "--push-option", "--repo", "--receive-pack", "--exec"),
    "--recurse-submodules",
)
# Every long option of `git push`: git takes any start of one that no other has.
_PUSH_OPTIONS = (
    *("--all", "--atomic", "--branches", "--delete", "--dry-run", "--exec"),
    *("--follow-tags", "--force", "--force-if-includes", "--force-with-lease"),
    *("--ipv4", "--ipv6", "--mirror", "--no-verify", "--porcelain", "--progress"),
    *("--prune", "--push-option", "--quiet", "--receive-pack"),
    *("--recurse-submodules", "--repo", "--set-upstream", "--signed", "--tags"),
    *("--thin", "--verbose", "--verify"),
)


class PushSplit(NamedTuple):
    """The words of a push, its options apart from the rest."""

    options: tuple[str, ...]  # without the values they take
    rest: tuple[str, ...]  # the remote, when it is written, and the refspecs
    repo: str  # what `--repo` names, or ""


def _in_full(word: str) -> str:
    """Write out a long option of `git push` that is cut short, its value kept.

    `--dry-run` is left as written: the merge gate lets a dry run through, and
    only the whole word, or `-n`, is taken for one.
    """
    name, equals, value = word.partition("=")
    if not name.startswith("--") or name in _PUSH_OPTIONS:
        return word
    found = [option for option in _PUSH_OPTIONS if option.startswith(name)]
    if len(found) != 1 or found == ["--dry-run"]:
        return word
    return f"{found[0]}{equals}{value}"


def _ends_in_o(option: str) -> bool:
    """Say whether a bundle of short options, such as `-fo`, takes the next word."""
    # What follows the first `o` is its value, so only a last `o` has none yet.
    return not option.startswith("--") and option.find("o") == len(option) - 1


def split_push(words: Sequence[str]) -> PushSplit:
    """Split the words after `push` into the options and the rest."""
    options, rest, repo = [], [], ""
    left = iter(words)
    for word in left:
        option = _in_full(word)
        if option in _PUSH_VALUES:
            value = next(left, "")
            repo = value if option == "--repo" else repo
        elif _negated(option) == "--repo":
            options.append(option)
            repo = ""
        elif option.startswith("--repo="):
            repo = option.removeprefix("--repo=")
        elif option.startswith("-"):
            options.append(option)
            if _ends_in_o(option):
                next(left, "")
        else:
            rest.append(word)
    return PushSplit(tuple(options), tuple(rest), repo)


class PushWords(NamedTuple):
    """What the words of a push name."""

    remote: str  # "" when none is named
    refspecs: tuple[str, ...]  # as written, `+` kept, `tag <name>` written out
    delete: bool
    tags: bool
    every_branch: bool  # `--all`, `--branches` or `--mirror`


def _short_delete(option: str) -> bool:
    """Say whether a bundle of short options, such as `-fd`, holds `-d`."""
    # What follows an `o` is the value of `-o`, and no option.
    return not option.startswith("--") and "d" in option.partition("o")[0]


def _refspecs(words: Sequence[str]) -> tuple[str, ...]:
    """Give each refspec as written, reading `tag <name>` as git does."""
    found = []
    left = iter(words)
    for word in left:
        if word == "tag" and (name := next(left, "")):
            found.append(f"refs/tags/{name}:refs/tags/{name}")
        else:
            found.append(word)
    return tuple(found)


def _negated(option: str) -> str:
    """Give the long option that a `--no-` one takes back, or "".

    It may be cut short, as long as no other option has the same start.
    """
    if not option.startswith("--no-"):
        return ""
    name = "--" + option.removeprefix("--no-")
    names = [known for known in _PUSH_OPTIONS if known != "--no-verify"]
    if name in names:
        return name
    found = [known for known in names if known.startswith(name)]
    return found[0] if len(found) == 1 else ""


def still_set(options: Sequence[str]) -> set[str]:
    """Give what the options leave set, each `--no-` taking back what came before.

    `-d` is given as `--delete` and `-n` as `--dry-run`. `--all` and `--branches`
    are one switch in git, so the negation of either takes both back.
    """
    found: set[str] = set()
    for option in options:
        if taken := _negated(option):
            same = {"--all", "--branches"}
            found -= same if taken in same else {taken}
        elif option == "-n":
            found.add("--dry-run")
        else:
            found.add("--delete" if _short_delete(option) else option)
    return found


def read_push(words: Sequence[str]) -> PushWords:
    """Read what the words after `push` name.

    A dry run is read as the push it rehearses.
    """
    options, rest, repo = split_push(words)
    given = still_set(options)
    return PushWords(
        remote=rest[0] if rest else repo,
        refspecs=_refspecs(rest[1:]),
        delete="--delete" in given,
        tags="--tags" in given,
        every_branch=bool({"--all", "--branches", "--mirror"} & given),
    )
