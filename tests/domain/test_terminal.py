"""What keys send, and what a program's output looks like on the screen."""

import pytest

from asdlc.domain.terminal import HEIGHT, KEYS, WIDTH, keys, misspelt, screens


def rows(*pieces: str | bytes) -> dict[int, str]:
    """Give the rows of the last screen that hold something, numbered from 1."""
    sent = [p.encode() if isinstance(p, str) else p for p in pieces]
    return {n: row for n, row in enumerate(screens(sent)[-1], 1) if row}


def test_a_step_is_typed_a_key_at_a_time():
    assert keys("1a<ENTER><F10>é") == (b"1", b"a", b"\r", b"\x1b[21~", "é".encode())


def test_a_letter_held_with_control_is_a_key():
    assert keys("<CTRL-C>") == (b"\x03",)


@pytest.mark.parametrize("typed", ["<", "a < b > c", "<b>", "<>"])
def test_what_does_not_look_like_a_key_is_typed_as_it_is(typed):
    assert b"".join(keys(typed)) == typed.encode()
    assert misspelt(typed) == ()


def test_a_name_that_looks_like_a_key_and_is_none_is_found():
    assert misspelt("1<ENTRE><ENTER><RETURN>") == ("ENTRE", "RETURN")


def test_every_piece_of_output_has_a_screen_of_the_terminals_size():
    seen = screens([b"", b"one", b""])
    assert [len(screen) for screen in seen] == [HEIGHT] * 3
    assert [screen[0] for screen in seen] == ["", "one", "one"]


@pytest.mark.parametrize(
    ("sent", "left"),
    [
        ("\x1b[3;5HX", {3: "    X"}),
        ("\x1b[HX", {1: "X"}),
        ("\x1b[4dX", {4: "X"}),
        ("ab\x1b[3GX", {1: "abX"}),
        ("abc\x1b[2DX", {1: "aXc"}),
        ("a\r\nb\x1b[AX", {1: "aX", 2: "b"}),
        ("a\tb", {1: "a       b"}),
        ("abc\b\bX", {1: "aXc"}),
        ("abcdef\x1b[1;3H\x1b[K", {1: "ab"}),
        ("abcdef\x1b[1;3H\x1b[1K", {1: "   def"}),
        ("abcdef\x1b[1;3H\x1b[2P", {1: "abef"}),
        ("abcdef\x1b[1;3H\x1b[2@", {1: "ab  cdef"}),
        ("abcdef\x1b[1;3H\x1b[2X", {1: "ab  ef"}),
        ("abc\x1b[1;2H\x1b[4hX\x1b[4lY", {1: "aXYc"}),
        ("a\r\nb\r\nc\x1b[2;1H\x1b[J", {1: "a"}),
        ("a\r\nb\r\nc\x1b[2;1H\x1b[M", {1: "a", 2: "c"}),
        ("a\r\nb\r\nc\x1b[2;1H\x1b[L", {1: "a", 3: "b", 4: "c"}),
        ("a\r\nb\x1b[H\x1b[2J", {}),
        ("\x1b7ab\x1b8X", {1: "Xb"}),
        ("\x1b[7;1mbold\x1b[m \x1b]0;title\x07on", {1: "bold on"}),
        ("a\x1b[?25l\x1b[>4;2m\x1b[!pb", {1: "ab"}),
        ("\x1b(0lqk\x1b(Bq", {1: "┌─┐q"}),
    ],
)
def test_a_sequence_leaves_the_screen_a_terminal_would(sent, left):
    assert rows(sent) == left


def test_a_character_repeated_by_count_is_all_there():
    """`TERM=xterm` offers `rep`, and ncurses sends a rule as one dash and a count."""
    assert rows("-\x1b[39b|") == {1: "-" * 40 + "|"}
    assert rows("\x1b(0q\x1b[2b") == {1: "───"}


def test_the_last_column_wraps_only_when_more_is_written():
    line = "x" * WIDTH
    assert rows(line) == {1: line}
    assert rows(line, "\r\ny") == {1: line, 2: "y"}
    assert rows(line, "y") == {1: line, 2: "y"}
    assert rows("\x1b[?7l", line, "y") == {1: "x" * (WIDTH - 1) + "y"}


def test_the_last_row_scrolls():
    assert rows("a\r\n" * HEIGHT) == {n: "a" for n in range(1, HEIGHT)}


def test_only_the_rows_between_the_margins_scroll():
    sent = "1\r\n2\r\n3\r\n4\x1b[2;3r"
    assert rows(sent, "\x1b[3;1H\n") == {1: "1", 2: "3", 4: "4"}
    assert rows(sent, "\x1b[2;1H\x1bM") == {1: "1", 3: "2", 4: "4"}


def test_a_program_that_took_the_whole_screen_gives_it_back():
    assert rows("before", "\x1b[?1049hmenu") == {1: "      menu"}
    assert rows("before", "\x1b[?1049hmenu", "\x1b[?1049l!") == {1: "before!"}


def test_a_sequence_cut_in_two_is_read_whole():
    assert rows("a\x1b[3", ";2Hb", b"\xc3", b"\xa9") == {1: "a", 3: " bé"}


def test_bytes_that_are_not_utf_8_are_each_shown_as_a_character():
    assert rows(b"\xa3 and \xa4") == {1: "£ and ¤"}


def test_no_two_keys_send_the_same_but_those_that_are_one_key():
    """Control and I is Tab, and Control and M is Return, on every terminal."""
    sent = {name: code for name, code in KEYS.items() if not name.startswith("CTRL-")}
    assert len(set(sent.values())) == len(sent)
    assert (KEYS["CTRL-I"], KEYS["CTRL-M"]) == (KEYS["TAB"], KEYS["ENTER"])
