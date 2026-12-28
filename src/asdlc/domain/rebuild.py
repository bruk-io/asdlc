"""A rebuild judged against the original: the settings, the cases, the verdicts.

A case is typed into the original and into the rebuild. What each did is a `Ran`,
and two of them are compared here. A case is the same only when nothing differs.
"""

import datetime
import hashlib
import json
import tomllib
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from fnmatch import fnmatchcase
from itertools import zip_longest
from typing import Any

from asdlc.domain import terminal
from asdlc.domain.documents import Finding
from asdlc.domain.requirements import Requirement, Standing
from asdlc.domain.terminal import Screen

SETTINGS = ".asdlc/rebuild.toml"
CASES = ".asdlc/rebuild/cases"
NOON = datetime.time(12)
SECONDS = 60
_PASSED_ON = ("HOME", "USER", "PATH", "TMPDIR")


class Name(StrEnum):
    """The two sides of a comparison."""

    OLD = "old"
    NEW = "new"


@dataclass(frozen=True)
class Side:
    """How the original or the rebuild is run. Each is a line for `sh -c`."""

    command: str
    setup: str = ""  # run first, to turn the case's text into the files it keeps
    records: str = ""  # run last, to print its data files as text
    env: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Settings:
    intents: tuple[str, ...]  # whose requirements each need a case
    new: Side
    old: Side | None = None  # None where only recordings are judged by
    ignore: tuple[str, ...] = ()  # patterns of files that are not compared
    seconds: int = SECONDS
    without_case: tuple[tuple[str, str], ...] = ()  # a requirement and the reason


@dataclass(frozen=True)
class Decided:
    """A difference a person chose. One with no line and text covers its place."""

    place: str
    why: str
    by: str
    line: int | None = None
    new: str | None = None


@dataclass(frozen=True)
class Case:
    """One session: with `steps` in a terminal, and without them a batch job."""

    name: str
    about: str
    proves: tuple[str, ...]
    program: str = ""
    date: datetime.datetime | None = None
    start: str = ""  # a prepared folder its files are copied from
    steps: tuple[str, ...] | None = None
    input: str = ""
    files: tuple[tuple[str, str], ...] = ()
    decided: tuple[Decided, ...] = ()

    @property
    def intent(self) -> str:
        """The intent whose requirement it proves first."""
        return self.proves[0].rpartition(".")[0] if self.proves else ""


@dataclass(frozen=True)
class Ran:
    """What one side did. `fault` says why it cannot be judged by, if it cannot."""

    screens: tuple[Screen, ...]
    end: str
    outputs: tuple[tuple[str, str], ...]  # files, prints and records, by place
    fault: str = ""


@dataclass(frozen=True)
class Difference:
    """One line that is not the same. A side that lacks the line has None."""

    place: str
    line: int
    old: str | None
    new: str | None


class Verdict(StrEnum):
    SAME = "same"
    DECIDED = "decided"
    DIFFERENT = "different"
    BROKEN = "broken"


PASSES = frozenset({Verdict.SAME, Verdict.DECIDED})


@dataclass(frozen=True)
class Judged:
    case: str
    intent: str
    verdict: Verdict
    differences: tuple[Difference, ...] = ()  # those nobody decided
    note: str = ""


# Reading the files a person writes.

_SETTINGS_KEYS = {
    "intents": list,
    "ignore": list,
    "seconds": int,
    "old": dict,
    "new": dict,
    "without_case": dict,
}
_SIDE_KEYS = {"command": str, "setup": str, "records": str, "env": dict}
_CASE_KEYS = {
    "about": str,
    "proves": list,
    "program": str,
    "date": datetime.date,  # which a date with a time is too
    "start": str,
    "steps": list,
    "input": str,
    "files": dict,
    "decided": list,
}
_DECIDED_KEYS = {"place": str, "why": str, "by": str, "line": int, "new": str}
_WORDS = {
    list: "a list of strings",
    dict: "a table of strings",
    int: "a whole number",
    str: "a string",
    datetime.date: "a date, written without quotes",
}


def _wrong(held: Mapping[str, Any], keys: Mapping[str, type]) -> str | None:
    """Say which key is unknown, or holds the wrong kind of thing.

    An unknown key is refused, as a misspelt `records` would compare less.
    """
    for key, value in held.items():
        if key not in keys:
            return f"it has `{key}`, which is not one of: {', '.join(keys)}"
        kind = keys[key]
        if not isinstance(value, kind) or isinstance(value, bool):
            return f"`{key}` is not {_WORDS[kind]}"
    return None


def _strings(values: Collection[object]) -> bool:
    return all(isinstance(value, str) for value in values)


def _toml(text: str) -> dict[str, Any] | str:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as problem:
        return f"it is not TOML: {problem}"


def _side(name: str, held: Mapping[str, Any]) -> Side | str:
    if wrong := _wrong(held, _SIDE_KEYS):
        return f"[{name}]: {wrong}"
    if not held.get("command", "").strip():
        return f"[{name}] has no `command`"
    env = held.get("env", {})
    if not _strings(env.values()):
        return f"[{name}.env] is not a table of strings"
    return Side(
        held["command"],
        held.get("setup", ""),
        held.get("records", ""),
        tuple(env.items()),
    )


def read_settings(text: str) -> Settings | str:
    """Read the settings; give what is wrong with them when they cannot be used."""
    held = _toml(text)
    if isinstance(held, str):
        return held
    if wrong := _wrong(held, _SETTINGS_KEYS):
        return wrong
    for key in ("intents", "ignore"):
        if not _strings(held.get(key, ())):
            return f"`{key}` is not a list of strings"
    reasons = held.get("without_case", {})
    for id, reason in reasons.items():
        if not isinstance(reason, str) or not reason.strip():
            return f'[without_case] gives no reason for "{id}"'
    if held.get("seconds", SECONDS) < 1:
        return "`seconds` is not 1 or more"
    if "new" not in held:
        return "it has no [new], which says how the rebuild is run"
    new = _side("new", held["new"])
    old = _side("old", held["old"]) if "old" in held else None
    if isinstance(new, str):
        return new
    if isinstance(old, str):
        return old
    return Settings(
        tuple(held.get("intents", ())),
        new,
        old,
        tuple(held.get("ignore", ())),
        held.get("seconds", SECONDS),
        tuple(reasons.items()),
    )


def _decided(rows: Sequence[object]) -> tuple[Decided, ...] | str:
    found = []
    for row in rows:
        if not isinstance(row, dict):
            return "`decided` is not a list of [[decided]] tables"
        if wrong := _wrong(row, _DECIDED_KEYS):
            return f"[[decided]]: {wrong}"
        for key in ("place", "why", "by"):
            if not row.get(key, "").strip():
                return f"a [[decided]] has no `{key}`"
        found.append(Decided(**row))
    return tuple(found)


def _outside(name: str) -> bool:
    """Say whether a file's name leads out of the case's folder."""
    return name.startswith("/") or ".." in name.split("/")


def read_case(name: str, text: str) -> Case | str:
    """Read a case's file; give what is wrong with it when it is not one."""
    held = _toml(text)
    if isinstance(held, str):
        return held
    if wrong := _wrong(held, _CASE_KEYS):
        return wrong
    for key in ("proves", "steps"):
        if not _strings(held.get(key, ())):
            return f"`{key}` is not a list of strings"
    files = held.get("files", {})
    if not _strings(files.values()):
        return "[files] is not a table of strings"
    if out := next(filter(_outside, (*files, held.get("start", ""))), None):
        return f"'{out}' leads out of the case's folder"
    if "steps" in held and "input" in held:
        return "it has both `steps`, typed in a terminal, and `input`, for a batch job"
    if bad := [
        key for step in held.get("steps", ()) for key in terminal.misspelt(step)
    ]:
        return f"<{bad[0]}> is not a key. The keys are: {', '.join(terminal.KEYS)}"
    decided = _decided(held.get("decided", ()))
    if isinstance(decided, str):
        return decided
    date = held.get("date")
    if date is not None and not isinstance(date, datetime.datetime):
        date = datetime.datetime.combine(date, NOON)
    return Case(
        name,
        held.get("about", ""),
        tuple(held.get("proves", ())),
        held.get("program", ""),
        date,
        held.get("start", ""),
        tuple(held["steps"]) if "steps" in held else None,
        held.get("input", ""),
        tuple(files.items()),
        decided,
    )


# Running one.


def environment(
    given: Mapping[str, str], side: Side, case: Case, root: str
) -> dict[str, str]:
    """Give the variables a program is run with, and nothing else of the person's.

    `$ROOT` in a side's own variables is the repository, as it is in its lines.
    """
    dated = {}
    if case.date is not None:
        dated["COB_CURRENT_DATE"] = f"{case.date:%Y/%m/%d %H:%M:%S}"
    return {
        **{name: given[name] for name in _PASSED_ON if name in given},
        "TERM": "xterm",
        "LC_ALL": "C.UTF-8",
        "ESCDELAY": "25",  # how long ncurses waits after Escape, in milliseconds
        **dated,
        **{name: value.replace("$ROOT", root) for name, value in side.env},
        "ROOT": root,
        "PROGRAM": case.program,
    }


def compared(path: str, ignore: Sequence[str]) -> bool:
    """Say whether a file a program left is one to compare."""
    return not any(fnmatchcase(path, pattern) for pattern in ignore)


def _crash(status: int, said: str) -> str:
    """Name a crash: a signal, or the COBOL runtime giving up. Else nothing."""
    if status < 0:
        return f"signal {-status}"
    if status and "libcob:" in said and "error:" in said:
        words = next(line for line in said.splitlines() if "error:" in line)
        return words.partition("error:")[2].strip()
    return ""


def _not_started(status: int, said: str) -> str:
    """Give the shell's words when it found no program to start. Else nothing."""
    if status not in (126, 127):  # not a program it can run, not there
        return ""
    words = next((line for line in said.splitlines() if line.startswith("sh: ")), "")
    return f"it could not be started: {words.removeprefix('sh: ')}" if words else ""


def ran(
    pieces: Sequence[bytes],
    status: int | None,
    waiting: bool,
    outputs: Mapping[str, bytes],
    broke: str = "",
) -> Ran:
    """Say what a side did, from what it wrote, how it ended and what it left.

    `status` is None for a program that was still running. `waiting` says it was
    then waiting for a key, and otherwise its time was up. `broke` is why its
    set-up or its dump of records failed.
    """
    seen = terminal.screens(pieces)
    texts = tuple((place, held.decode("latin-1")) for place, held in outputs.items())
    if status is None:
        end = "waiting" if waiting else "stopped"
        fault = "" if waiting else "it did not finish in the time a case has"
    else:
        end = f"exit {status}" if status >= 0 else f"signal {-status}"
        said = "\n".join((*(seen[-1] if seen else ()), dict(texts).get("errors", "")))
        crash = _crash(status, said)
        fault = _not_started(status, said) or (f"it crashed: {crash}" if crash else "")
    return Ran(seen, end, texts, broke or fault)


def broke(what: str, status: int | None, said: bytes) -> str:
    """Say how a side's set-up or its dump of records failed."""
    how = "did not finish" if status is None else f"exited {status}"
    words = " ".join(said.decode("latin-1").split())[-200:]
    return f"its {what} {how}: {words}" if words else f"its {what} {how}"


# Comparing two.


def place_of(screen: int) -> str:
    """Name a screen by the step it came after."""
    return f"step {screen}" if screen else "start"


def _lines(place: str, old: Sequence[str], new: Sequence[str]) -> list[Difference]:
    pairs = enumerate(zip_longest(old, new), 1)
    return [Difference(place, n, a, b) for n, (a, b) in pairs if a != b]


def differences(old: Ran, new: Ran) -> tuple[Difference, ...]:
    """Give every line that is not the same: screens, the end, then what was left."""
    found = []
    for number, (a, b) in enumerate(zip_longest(old.screens, new.screens)):
        found += _lines(place_of(number), a or (), b or ())
    if old.end != new.end:
        found.append(Difference("end", 1, old.end, new.end))
    left, right = dict(old.outputs), dict(new.outputs)
    for place in sorted(left.keys() | right.keys()):
        a, b = left.get(place), right.get(place)
        if a is None or b is None:
            # A side with no such file is not one with an empty file.
            found.append(
                Difference(
                    place,
                    0,
                    None if a is None else "it is there",
                    None if b is None else "it is there",
                )
            )
        else:
            found += _lines(place, a.split("\n"), b.split("\n"))
    return tuple(found)


def _covers(decided: Decided, found: Difference) -> bool:
    return (
        decided.place == found.place
        and decided.line in (None, found.line)
        and decided.new in (None, found.new)
    )


def _unseen(decided: Decided) -> Difference:
    said = f"decided by {decided.by}, and not seen: {decided.why}"
    return Difference(decided.place, decided.line or 0, None, said)


def judge(case: Case, old: Ran, new: Ran) -> Judged:
    """Give the verdict on a case.

    A case the original cannot be judged by is broken, whatever the rebuild did:
    two programs that both hang are not the same. A decided difference that is
    not there is reported, as the rebuild does not do what was decided.
    """

    def judged(
        verdict: Verdict, found: tuple[Difference, ...] = (), note: str = ""
    ) -> Judged:
        return Judged(case.name, case.intent, verdict, found, note)

    if old.fault:
        return judged(Verdict.BROKEN, note=f"the original: {old.fault}")
    every = differences(old, new)
    left = tuple(d for d in every if not any(_covers(one, d) for one in case.decided))
    unseen = tuple(
        _unseen(one)
        for one in case.decided
        if not any(_covers(one, found) for found in every)
    )
    if new.fault:
        return judged(
            Verdict.DIFFERENT, left + unseen, note=f"the rebuild: {new.fault}"
        )
    if left or unseen:
        return judged(Verdict.DIFFERENT, left + unseen)
    typed = len(old.screens) - 1
    note = ""
    if case.steps is not None and typed < len(case.steps):
        note = f"both ended after step {typed} of {len(case.steps)}"
    return judged(Verdict.DECIDED if case.decided else Verdict.SAME, note=note)


def repeated(case: Case, first: Ran, second: Ran) -> Judged:
    """Say whether two runs of the original agree, and so can stand for it.

    One it crashes in or does not finish is kept too, and stays broken.
    """
    found = differences(first, second)
    if found:
        why = "two runs of the original differ, so nothing was kept"
        return Judged(case.name, case.intent, Verdict.DIFFERENT, found, why)
    if first.fault:
        why = f"the original: {first.fault}"
        return Judged(case.name, case.intent, Verdict.BROKEN, note=why)
    return Judged(case.name, case.intent, Verdict.SAME, note="recorded")


@dataclass(frozen=True)
class Score:
    """How many cases of an intent had each verdict, in the order of `Verdict`."""

    intent: str
    counts: tuple[int, ...]


def scores(found: Sequence[Judged]) -> tuple[Score, ...]:
    """Count the verdicts of each intent, naming no case."""
    counted: dict[str, Counter[Verdict]] = {}
    for one in found:
        counted.setdefault(one.intent, Counter())[one.verdict] += 1
    return tuple(
        Score(intent, tuple(counts[verdict] for verdict in Verdict))
        for intent, counts in sorted(counted.items())
    )


@dataclass(frozen=True)
class Told:
    """One line of what a side did: a key typed, a row of a screen, or of a file."""

    place: str
    line: int  # 0 for the keys of a step
    text: str


def told(case: Case, did: Ran) -> tuple[Told, ...]:
    """Tell what a side did, step by step, leaving out the rows that are blank."""
    found = []
    for number, screen in enumerate(did.screens):
        if number:
            found.append(Told(place_of(number), 0, (case.steps or ())[number - 1]))
        found += [
            Told(place_of(number), n, row) for n, row in enumerate(screen, 1) if row
        ]
    for place, text in did.outputs:
        rows = text.removesuffix("\n").split("\n") if text else []
        found += [Told(place, n, row) for n, row in enumerate(rows, 1)]
    found.append(Told("end", 1, did.fault or did.end))
    return tuple(found)


@dataclass(frozen=True)
class Asked:
    """What `asdlc rebuild start` was asked, as far as it can be refused."""

    has_old: bool
    record: bool = False
    from_record: bool = False
    hidden: bool = False
    hidden_inside: bool = False  # the hidden folder is in the repository
    cases: bool = False
    named: bool = False


def refusal(asked: Asked) -> str | None:
    """Say why a start is not made, if it is not."""
    if asked.record and asked.from_record:
        return "--record runs the original and --from-record does not: give one"
    if asked.hidden:
        if asked.hidden_inside:
            return (
                "the hidden cases are inside the repository, where whoever builds "
                "reads them. Move them out of it"
            )
        if asked.record or asked.cases:
            return "--hidden only counts. Record or read those cases with --cases"
        if asked.named:
            return "--hidden names no case. Run one with --cases"
    if not asked.has_old and not asked.from_record:
        return (
            f"{SETTINGS} has no [old], so there is no original to run. Judge by its "
            "recordings with --from-record"
        )
    return None


# What the original did, kept.


def digest(case: Case, prepared: Sequence[tuple[str, bytes]]) -> str:
    """Name what a case gives a program, so a recording of another is known."""
    given = (
        case.program,
        str(case.date),
        case.steps,
        case.input,
        sorted(case.files),
        [(path, hashlib.sha256(held).hexdigest()) for path, held in sorted(prepared)],
    )
    return hashlib.sha256(json.dumps(given).encode()).hexdigest()[:16]


def recorded(old: Ran, given: str) -> str:
    """Write what the original did, so that a change to it reads well in a diff."""
    held = {
        "given": given,
        "end": old.end,
        "fault": old.fault,
        "screens": [list(screen) for screen in old.screens],
        "outputs": dict(old.outputs),
    }
    return json.dumps(held, indent=1) + "\n"


def read_recording(text: str | None, given: str) -> Ran:
    """Read a recording. One that cannot stand for the original has a fault."""

    def fault(why: str) -> Ran:
        return Ran((), "", (), why)

    if text is None:
        return fault("there is no recording of it. Run: asdlc rebuild start --record")
    try:
        held = json.loads(text)
        if held["given"] != given:
            return fault("the case has changed since it was recorded")
        return Ran(
            tuple(tuple(screen) for screen in held["screens"]),
            held["end"],
            tuple(sorted(held["outputs"].items())),
            held["fault"],
        )
    except ValueError, KeyError, TypeError, AttributeError:
        return fault("its recording cannot be read")


# Checking the cases against the requirements.


def _finding(path: str, rule: str, message: str) -> Finding:
    return Finding(path, rule, message)


def check(
    settings: Settings,
    cases: Sequence[Case],
    known: Sequence[Requirement],
    prepared: Collection[str],
    folder: str = CASES,
) -> tuple[Finding, ...]:
    """Say which requirements no case proves, and what the cases get wrong.

    `prepared` names the folders a case can start from.
    """
    standing = {one.id: one.standing for one in known}
    reasons = dict(settings.without_case)
    proven = {id for case in cases for id in case.proves}
    found = []

    def cites(path: str, id: str) -> None:
        if id not in standing:
            found.append(_finding(path, "proves", f"{id} is not a requirement"))
        elif standing[id] is not Standing.IN_FORCE:
            found.append(_finding(path, "proves", f"{id} is {standing[id]}"))

    for case in cases:
        path = f"{folder}/{case.name}.toml"
        if not case.proves:
            found.append(_finding(path, "proves", "it proves no requirement"))
        for id in case.proves:
            cites(path, id)
            slug = id.rpartition(".")[0]
            if id in standing and slug not in settings.intents:
                message = f"`intents` in {SETTINGS} does not list {slug}"
                found.append(_finding(path, "intents", message))
        if case.start and case.start not in prepared:
            message = f"there is no folder {folder}/start/{case.start}"
            found.append(_finding(path, "start", message))
    slugs = {id.rpartition(".")[0] for id in standing}
    for slug in settings.intents:
        if slug not in slugs:
            message = f"'{slug}' has no requirement"
            found.append(_finding(SETTINGS, "intents", message))
    for id in reasons:
        cites(SETTINGS, id)
        if id in proven:
            message = f"{id} has a case, so it needs no reason"
            found.append(_finding(SETTINGS, "without_case", message))
    for id, state in standing.items():
        wanted = (
            state is Standing.IN_FORCE and id.rpartition(".")[0] in settings.intents
        )
        if wanted and id not in proven and id not in reasons:
            found.append(_finding(folder, "coverage", f"no case proves {id}"))
    return tuple(dict.fromkeys(found))
