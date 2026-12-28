"""A terminal of 80 by 24: the bytes a key sends, and the screens output makes.

It keeps characters and where they are, and drops colour, highlighting and the
cursor. It answers what `TERM=xterm` tells a program it may send. That includes
`rep`, the last character repeated by count, which ncurses uses for rules and
blank fields. A sequence it does not know changes nothing.
"""

import codecs
import re
from collections.abc import Sequence

WIDTH, HEIGHT = 80, 24

type Screen = tuple[str, ...]  # one string a row, without the blanks at its end

KEYS = {
    "ENTER": b"\r",
    "ESC": b"\x1b",
    "TAB": b"\t",
    "BTAB": b"\x1b[Z",
    "BS": b"\x7f",
    "DEL": b"\x1b[3~",
    "INS": b"\x1b[2~",
    "UP": b"\x1bOA",
    "DOWN": b"\x1bOB",
    "RIGHT": b"\x1bOC",
    "LEFT": b"\x1bOD",
    "HOME": b"\x1bOH",
    "END": b"\x1bOF",
    "PGUP": b"\x1b[5~",
    "PGDN": b"\x1b[6~",
    "F1": b"\x1bOP",
    "F2": b"\x1bOQ",
    "F3": b"\x1bOR",
    "F4": b"\x1bOS",
    "F5": b"\x1b[15~",
    "F6": b"\x1b[17~",
    "F7": b"\x1b[18~",
    "F8": b"\x1b[19~",
    "F9": b"\x1b[20~",
    "F10": b"\x1b[21~",
    "F11": b"\x1b[23~",
    "F12": b"\x1b[24~",
    **{f"CTRL-{chr(64 + n)}": bytes([n]) for n in range(1, 27)},
}
_NAMED = re.compile(r"<([A-Z][A-Z0-9-]*)>")
_KEY = re.compile(rf"{_NAMED.pattern}|(.)", re.DOTALL)

# What `ESC ( 0` turns the letters into: lines, corners and the like.
_LINES = str.maketrans(
    "`afgjklmnopqrstuvwxyz{|}~",
    "◆▒°±┘┐┌└┼⎺⎻─⎼⎽├┤┴┬│≤≥π≠£·",
)

_TOKEN = re.compile(
    r"""
    \x1b\[ (?P<mark>[<-?]?) (?P<numbers>[0-9;:]*) (?P<between>[ -/]*) (?P<final>[@-~])
    | \x1b [\]PX^_] .*? (?: \x07 | \x1b\\ )
    | \x1b (?P<set>[()*+]) (?P<charset>.)
    | \x1b (?P<escape>[ -/]* [0-Z\\`-~])
    | (?P<plain>[^\x00-\x1f\x7f]+)
    | (?P<control>[\x00-\x1a\x1c-\x1f\x7f])
    """,
    re.DOTALL | re.VERBOSE,
)


def misspelt(step: str) -> tuple[str, ...]:
    """Give each `<NAME>` in a step that is no key, and would be typed as it is."""
    return tuple(name for name in _NAMED.findall(step) if name not in KEYS)


def keys(step: str) -> tuple[bytes, ...]:
    """Give the bytes of each key of a step: `ab<ENTER>` is three keys."""
    typed: list[bytes] = []
    for found in _KEY.finditer(step):
        name = found[1]
        if name in KEYS:
            typed.append(KEYS[name])
        else:
            typed += [character.encode() for character in found[0]]
    return tuple(typed)


def _as_latin_1(problem: UnicodeError) -> tuple[str, int]:
    """Read a byte that is not UTF-8 as Latin-1, so that no two bytes look alike."""
    assert isinstance(problem, UnicodeDecodeError)
    return problem.object[problem.start : problem.end].decode("latin-1"), problem.end


codecs.register_error("asdlc-latin-1", _as_latin_1)


def _blank() -> list[str]:
    return [" "] * WIDTH


class _Terminal:
    """The state between one character and the next."""

    def __init__(self) -> None:
        self.decoder = codecs.getincrementaldecoder("utf-8")("asdlc-latin-1")
        self.rest = ""  # a sequence cut off where the output was
        self.kept: tuple[list[list[str]], int, int] | None = None
        self.reset()

    def reset(self) -> None:
        self.rows = [_blank() for _ in range(HEIGHT)]
        self.x = self.y = 0
        self.full = False  # the last column is written, and the next one wraps
        self.top, self.bottom = 0, HEIGHT - 1
        self.saved = (0, 0)
        self.wraps, self.inserts = True, False
        self.drawing = {"(": False, ")": False}
        self.shifted = "("
        self.last = " "

    def feed(self, output: bytes) -> None:
        written = self.rest + self.decoder.decode(output)
        at = 0
        while found := _TOKEN.match(written, at):
            at = found.end()
            if found["plain"]:
                self.write(found["plain"])
            elif found["control"]:
                self.control(found["control"])
            elif found["final"]:
                self.sequence(found)
            elif found["set"]:
                self.drawing[found["set"]] = found["charset"] == "0"
            elif found["escape"]:
                self.escape(found["escape"])
        self.rest = written[at:]

    def screen(self) -> Screen:
        return tuple("".join(row).rstrip() for row in self.rows)

    def write(self, characters: str) -> None:
        if self.drawing.get(self.shifted):
            characters = characters.translate(_LINES)
        for character in characters:
            if self.full and self.wraps:
                self.x = 0
                self.down()
            row = self.rows[self.y]
            if self.inserts:
                row.insert(self.x, character)
                row.pop()
            else:
                row[self.x] = character
            self.full = self.x == WIDTH - 1
            self.x = min(self.x + 1, WIDTH - 1)
            self.last = character

    def move(self, x: int, y: int) -> None:
        self.x = min(max(x, 0), WIDTH - 1)
        self.y = min(max(y, 0), HEIGHT - 1)
        self.full = False

    def upwards(self, count: int) -> int:
        """Give the row so many up, stopping at the margin when inside it."""
        return max(self.y - count, self.top if self.y >= self.top else 0)

    def downwards(self, count: int) -> int:
        """Give the row so many down, stopping at the margin when inside it."""
        last = self.bottom if self.y <= self.bottom else HEIGHT - 1
        return min(self.y + count, last)

    def scroll(self, top: int, count: int) -> None:
        """Move the rows from `top` to the margin up, or down for a count below 0."""
        span = self.bottom - top + 1
        for _ in range(min(abs(count), span)):
            if count > 0:
                del self.rows[top]
                self.rows.insert(self.bottom, _blank())
            else:
                del self.rows[self.bottom]
                self.rows.insert(top, _blank())

    def down(self) -> None:
        self.full = False
        if self.y == self.bottom:
            self.scroll(self.top, 1)
        else:
            self.y = min(self.y + 1, HEIGHT - 1)

    def up(self) -> None:
        self.full = False
        if self.y == self.top:
            self.scroll(self.top, -1)
        else:
            self.y = max(self.y - 1, 0)

    def control(self, character: str) -> None:
        match character:
            case "\r":
                self.move(0, self.y)
            case "\n" | "\v" | "\f":
                self.down()
            case "\b":
                self.move(self.x - 1, self.y)
            case "\t":
                self.move((self.x // 8 + 1) * 8, self.y)
            case "\x0e":
                self.shifted = ")"
            case "\x0f":
                self.shifted = "("

    def escape(self, name: str) -> None:
        match name:
            case "7":
                self.saved = (self.x, self.y)
            case "8":
                self.move(*self.saved)
            case "D":
                self.down()
            case "E":
                self.x = 0
                self.down()
            case "M":
                self.up()
            case "c":
                self.reset()

    def sequence(self, found: re.Match[str]) -> None:
        numbers = [int(n) for n in re.split("[;:]", found["numbers"]) if n]
        given = numbers[0] if numbers else 0
        if found["between"]:
            return
        if found["mark"]:
            if found["mark"] == "?" and found["final"] in "hl":
                for mode in numbers:
                    self.private(mode, found["final"] == "h")
            return
        self.plain_sequence(found["final"], given, max(given, 1), numbers)

    def plain_sequence(
        self, final: str, given: int, count: int, numbers: Sequence[int]
    ) -> None:
        row = self.rows[self.y]
        match final:
            case "H" | "f":
                self.move((numbers[1] if len(numbers) > 1 else 1) - 1, count - 1)
            case "A":
                self.move(self.x, self.upwards(count))
            case "B" | "e":
                self.move(self.x, self.downwards(count))
            case "C" | "a":
                self.move(self.x + count, self.y)
            case "D":
                self.move(self.x - count, self.y)
            case "E":
                self.move(0, self.downwards(count))
            case "F":
                self.move(0, self.upwards(count))
            case "G" | "`":
                self.move(count - 1, self.y)
            case "d":
                self.move(self.x, count - 1)
            case "I":
                self.move((self.x // 8 + count) * 8, self.y)
            case "Z":
                self.move(((self.x + 7) // 8 - count) * 8, self.y)
            case "J" | "K":
                self.erase(final, given)
            case "@":
                room = min(count, WIDTH - self.x)
                row[self.x : self.x] = [" "] * room
                del row[WIDTH:]
            case "P":
                del row[self.x : self.x + count]
                row += [" "] * (WIDTH - len(row))
            case "X":
                end = min(self.x + count, WIDTH)
                row[self.x : end] = [" "] * (end - self.x)
            case "L" | "M" if self.top <= self.y <= self.bottom:
                self.scroll(self.y, count if final == "M" else -count)
                self.move(0, self.y)
            case "S" | "T":
                self.scroll(self.top, count if final == "S" else -count)
            case "b":
                self.write_as_is(self.last * count)
            case "r":
                self.margins(numbers)
            case "h" | "l" if 4 in numbers:
                self.inserts = final == "h"
            case "s":
                self.saved = (self.x, self.y)
            case "u":
                self.move(*self.saved)

    def write_as_is(self, characters: str) -> None:
        """Write a character that was drawn already, so it is not translated again."""
        shifted, self.shifted = self.shifted, ""
        self.write(characters)
        self.shifted = shifted

    def margins(self, numbers: Sequence[int]) -> None:
        top = max(numbers[0] if numbers else 1, 1) - 1
        bottom = min(numbers[1] if len(numbers) > 1 else HEIGHT, HEIGHT) - 1
        if top < bottom:
            self.top, self.bottom = top, bottom
            self.move(0, 0)

    def erase(self, what: str, how: int) -> None:
        """Erase of the row (`K`) or the screen (`J`): the rest, the start, or all."""
        row = self.rows[self.y]
        if how == 0:
            row[self.x :] = [" "] * (WIDTH - self.x)
        elif how == 1:
            row[: self.x + 1] = [" "] * (self.x + 1)
        elif how == 2:
            row[:] = _blank()
        if what == "J":
            others = {
                0: range(self.y + 1, HEIGHT),
                1: range(self.y),
                2: range(HEIGHT),
            }
            for other in others.get(how, ()):
                self.rows[other] = _blank()

    def private(self, mode: int, on: bool) -> None:
        if mode == 7:
            self.wraps = on
        elif mode in (47, 1047, 1049):
            # A program that takes the whole screen gives the one before it back.
            if on and self.kept is None:
                self.kept = (self.rows, self.x, self.y)
                self.rows = [_blank() for _ in range(HEIGHT)]
            elif not on and self.kept is not None:
                self.rows, x, y = self.kept
                self.kept = None
                self.move(x, y)


def screens(output: Sequence[bytes]) -> tuple[Screen, ...]:
    """Give the screen after each piece of a program's output, from an empty one."""
    terminal, seen = _Terminal(), []
    for piece in output:
        terminal.feed(piece)
        seen.append(terminal.screen())
    return tuple(seen)
