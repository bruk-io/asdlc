"""The parcel counter and its takings, rebuilt from old/postage.cbl and takings.cbl.

`parcels.py postage` is the counter and `parcels.py takings` the day's report. The
rules are the functions at the top, each with the requirement it keeps.
"""

import os
import subprocess
import sys
import termios
import tty
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

SENT = Path("sent.txt")
REPORT = Path("takings.txt")
ZONES = {"H": (250, 35), "A": (975, 120)}  # the first 500 g, and each 100 g after


def price(grams: int, zone: str) -> int:
    """Give a parcel's price in cents: postage.R3."""
    first, more = ZONES[zone]
    return first + more * ((max(grams - 500, 0) + 99) // 100)


def shown(cents: int) -> str:
    """Give an amount as it is shown and printed, in six places."""
    return f"{cents / 100:6.2f}"


def sent_line(day: datetime, zone: str, grams: int, cents: int) -> str:
    """Give the line kept for a parcel: postage.R4."""
    return f"{day:%Y%m%d}{zone}{grams:04}{cents:05}\n"


def takings(lines: Sequence[str]) -> tuple[int, dict[str, int]]:
    """Count the parcels and add up each zone, up to 999.99: takings.R1 and R2."""
    totals = dict.fromkeys(ZONES, 0)
    for line in lines:
        zone = "H" if line[8] == "H" else "A"
        totals[zone] = (totals[zone] + int(line[13:18])) % 100_000
    return len(lines), totals


def typed(held: str, at: int, key: str) -> tuple[str, int]:
    """Change a field by a key: postage.R2. Give what it holds and the place in it."""
    if key == "\x7f":
        if at == 0:
            return held, at
        fill = "0" if held.isdigit() else " "
        return held[: at - 1] + held[at:] + fill, at - 1
    if not key.isprintable() or (held.isdigit() and not key.isdigit()):
        return held, at
    return held[:at] + key + held[at + 1 :], min(at + 1, len(held) - 1)


def today() -> datetime:
    """Give the date, which COB_CURRENT_DATE sets as it does for the original."""
    given = os.environ.get("COB_CURRENT_DATE")
    return datetime.strptime(given, "%Y/%m/%d %H:%M:%S") if given else datetime.now()


def show(row: int, column: int, words: str) -> None:
    sys.stdout.write(f"\x1b[{row};{column}H{words}")
    sys.stdout.flush()


def ask(row: int, column: int, held: str) -> str:
    """Let a field be typed over until Return."""
    at = 0
    while True:
        show(row, column, held)
        show(row, column + at, "")
        key = os.read(0, 16).decode()
        if key == "\r":
            return held
        held, at = typed(held, at, key)


def send_parcel() -> str:
    """Price one parcel, and keep it when told to. Give the message that says so."""
    show(1, 1, "\x1b[J")
    show(1, 30, "SEND A PARCEL")
    show(5, 10, "Weight in grams")
    show(6, 10, "Zone (H home, A abroad)")
    grams = int(ask(5, 40, "0000"))
    if grams == 0:
        return "No weight, nothing sent"
    zone = " "
    while zone not in ZONES:
        zone = ask(6, 40, zone).upper()
    cents = price(grams, zone)
    show(8, 10, "Price")
    show(8, 40, shown(cents))
    show(10, 10, "Send it (Y/N) [ ]")
    if ask(10, 25, " ").upper() != "Y":
        return "Not sent"
    with SENT.open("a") as kept:
        kept.write(sent_line(today(), zone, grams, cents))
    return "Sent"


def counter() -> None:
    """The menu, until X."""
    message = ""
    while True:
        show(1, 1, "\x1b[J")
        show(1, 30, "PARCEL COUNTER")
        show(5, 10, "1  Send a parcel")
        show(6, 10, "X  Leave")
        show(22, 10, message)
        show(9, 10, "Choice [ ]")
        choice = ask(9, 18, " ").upper()
        if choice == "X":
            return
        message = send_parcel() if choice == "1" else "Choose 1 or X"


def on_the_whole_screen() -> None:
    """Run the counter, and give the terminal back as it was."""
    before = termios.tcgetattr(0)
    tty.setraw(0)
    try:
        show(1, 1, "\x1b[?1049h")
        counter()
    finally:
        show(1, 1, "\x1b[?1049l")
        termios.tcsetattr(0, termios.TCSADRAIN, before)


def report() -> int:
    """Write and print the takings. Give 4 when nothing was sent: takings.R3."""
    lines = SENT.read_text().splitlines() if SENT.exists() else []
    count, totals = takings(lines)
    REPORT.write_text(
        f"Home      {shown(totals['H'])}\nAbroad    {shown(totals['A'])}\n"
    )
    subprocess.run(["lpr", str(REPORT)], check=False)
    print(f"PARCELS {count:04}")
    return 0 if count else 4


if __name__ == "__main__":
    sys.exit(report() if sys.argv[1:] == ["takings"] else on_the_whole_screen())
