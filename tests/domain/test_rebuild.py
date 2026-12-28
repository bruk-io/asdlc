"""What a case is, when two runs are the same, and what the check finds."""

import datetime
from dataclasses import replace

import pytest

from asdlc.domain import rebuild
from asdlc.domain.rebuild import (
    Asked,
    Case,
    Decided,
    Difference,
    Judged,
    Ran,
    Score,
    Settings,
    Side,
    Told,
    Verdict,
)
from asdlc.domain.requirements import Progress, Requirement, Standing

NEW = '[new]\ncommand = "new"\n'

# Reading.


def test_settings_are_read_whole():
    text = """
intents = ["pay"]
ignore = ["*.tmp"]
seconds = 5
[old]
command = "old"
setup = "load"
records = "dump"
env = { LIBRARY = "$ROOT/lib" }
[new]
command = "new"
[without_case]
"pay.R9" = "A person reads the manual."
"""
    assert rebuild.read_settings(text) == Settings(
        ("pay",),
        Side("new"),
        Side("old", "load", "dump", (("LIBRARY", "$ROOT/lib"),)),
        ("*.tmp",),
        5,
        (("pay.R9", "A person reads the manual."),),
    )


def test_settings_need_only_the_rebuild():
    found = rebuild.read_settings(NEW)
    assert found == Settings((), Side("new"), seconds=rebuild.SECONDS)


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("=", "it is not TOML"),
        ("", "it has no [new]"),
        ("[new]\n", "[new] has no `command`"),
        (NEW + '[old]\nsetup = "x"', "[old] has no `command`"),
        (NEW + 'record = "dump"', "[new]: it has `record`, which is not one of"),
        (NEW + "[new.env]\nA = 1", "[new.env] is not a table of strings"),
        ("ignored = []\n" + NEW, "it has `ignored`, which is not one of"),
        ('intents = "pay"\n' + NEW, "`intents` is not a list of strings"),
        ("intents = [1]\n" + NEW, "`intents` is not a list of strings"),
        ("seconds = 0\n" + NEW, "`seconds` is not 1 or more"),
        ("seconds = true\n" + NEW, "`seconds` is not a whole number"),
        (NEW + '[without_case]\n"pay.R1" = " "', "gives no reason for"),
    ],
)
def test_settings_that_cannot_be_used_say_why(text, why):
    found = rebuild.read_settings(text)
    assert isinstance(found, str)
    assert why in found


def test_a_case_typed_in_a_terminal_is_read_whole():
    text = """
about = "Overtime"
proves = ["pay.R2", "tax.R1"]
program = "payslip"
date = 2017-03-15
start = "two-people"
steps = ["1<ENTER>"]
[files]
"hours.txt" = "40\\n"
[[decided]]
place = "step 1"
line = 3
new = "Total"
why = "The old heading was cut off."
by = "The payroll manager"
"""
    found = rebuild.read_case("overtime", text)
    assert found == Case(
        name="overtime",
        about="Overtime",
        proves=("pay.R2", "tax.R1"),
        program="payslip",
        date=datetime.datetime(2017, 3, 15, 12),
        start="two-people",
        steps=("1<ENTER>",),
        files=(("hours.txt", "40\n"),),
        decided=(
            Decided(
                "step 1",
                "The old heading was cut off.",
                "The payroll manager",
                3,
                "Total",
            ),
        ),
    )
    assert isinstance(found, Case)
    assert found.intent == "pay"


def test_a_case_with_no_steps_is_a_batch_job():
    found = rebuild.read_case("a", 'input = "5\\n"')
    assert isinstance(found, Case)
    assert (found.steps, found.input, found.intent) == (None, "5\n", "")


def test_a_case_with_an_empty_list_of_steps_is_not_a_batch_job():
    found = rebuild.read_case("a", "steps = []")
    assert isinstance(found, Case)
    assert found.steps == ()


def test_a_date_with_a_time_keeps_it():
    found = rebuild.read_case("a", "date = 2017-03-15T08:30:00")
    assert isinstance(found, Case)
    assert found.date == datetime.datetime(2017, 3, 15, 8, 30)


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("=", "it is not TOML"),
        ("step = []", "it has `step`, which is not one of"),
        ("steps = [1]", "`steps` is not a list of strings"),
        ('steps = ["<ENTRE>"]', "<ENTRE> is not a key"),
        ('steps = []\ninput = ""', "it has both `steps`"),
        ('date = "2017-03-15"', "`date` is not a date, written without quotes"),
        ("[files]\na = 1", "[files] is not a table of strings"),
        ('[files]\n"../a" = ""', "'../a' leads out of the case's folder"),
        ('[files]\n"/etc/a" = ""', "'/etc/a' leads out of the case's folder"),
        ('start = "../new"', "'../new' leads out of the case's folder"),
        ("decided = [1]", "`decided` is not a list of [[decided]] tables"),
        ('[[decided]]\nplace = "end"\nby = "x"', "a [[decided]] has no `why`"),
        ('[[decided]]\nplace = "end"\nwhy = "x"', "a [[decided]] has no `by`"),
        ('[[decided]]\nreason = "x"', "[[decided]]: it has `reason`"),
    ],
)
def test_a_file_that_is_no_case_says_why(text, why):
    found = rebuild.read_case("a", text)
    assert isinstance(found, str)
    assert why in found


# Running.

CASE = Case("a", "", ("pay.R1",), steps=("1", "2"))


def test_a_program_is_given_the_case_and_little_of_the_person():
    side = Side("x", env=(("LIBRARY", "$ROOT/lib"),))
    case = replace(
        CASE, program="payslip", date=datetime.datetime(2017, 3, 15, 8, 5, 9)
    )
    given = {"PATH": "/bin", "SECRET": "s", "COB_CURRENT_DATE": "today"}

    found = rebuild.environment(given, side, case, "/repo")

    assert found == {
        "PATH": "/bin",
        "TERM": "xterm",
        "LC_ALL": "C.UTF-8",
        "ESCDELAY": "25",
        "COB_CURRENT_DATE": "2017/03/15 08:05:09",
        "LIBRARY": "/repo/lib",
        "ROOT": "/repo",
        "PROGRAM": "payslip",
    }


def test_a_file_is_compared_unless_the_settings_ignore_it():
    assert rebuild.compared("sent.txt", ("*.tmp", "work/*"))
    assert not rebuild.compared("a.tmp", ("*.tmp",))
    assert not rebuild.compared("work/a", ("work/*",))


def test_a_run_gives_its_screens_and_what_it_left():
    found = rebuild.ran([b"one", b"\r\ntwo"], 0, False, {"file a": b"\xa3"})
    assert [screen[:2] for screen in found.screens] == [("one", ""), ("one", "two")]
    assert (found.end, found.outputs, found.fault) == ("exit 0", (("file a", "£"),), "")


@pytest.mark.parametrize(
    ("status", "waiting", "outputs", "end", "fault"),
    [
        (None, True, {}, "waiting", ""),
        (None, False, {}, "stopped", "it did not finish in the time a case has"),
        (3, False, {}, "exit 3", ""),
        (-11, False, {}, "signal 11", "it crashed: signal 11"),
        (
            1,
            False,
            {"errors": b"libcob: a.cbl: 9: error: module 'x' not found\n"},
            "exit 1",
            "it crashed: module 'x' not found",
        ),
        (
            127,
            False,
            {"errors": b"sh: 1: old/bin/pay: not found\n"},
            "exit 127",
            "it could not be started: 1: old/bin/pay: not found",
        ),
        (127, False, {"errors": b"no such account\n"}, "exit 127", ""),
        (0, False, {"errors": b"libcob: error: ignored\n"}, "exit 0", ""),
        (1, False, {"errors": b"error: no such account\n"}, "exit 1", ""),
    ],
)
def test_a_run_that_cannot_be_judged_by_has_a_fault(
    status, waiting, outputs, end, fault
):
    found = rebuild.ran([], status, waiting, outputs)
    assert (found.end, found.fault) == (end, fault)


def test_a_crash_is_read_from_the_last_screen_too():
    found = rebuild.ran([b"menu\r\nlibcob: error: out of range"], 1, False, {})
    assert found.fault == "it crashed: out of range"


def test_a_failed_dump_of_records_is_a_fault():
    broke = rebuild.broke("dump of records", 2, b"no such\nfile")
    assert broke == "its dump of records exited 2: no such file"
    assert rebuild.ran([], 0, False, {}, broke).fault == broke
    assert rebuild.broke("set-up", None, b"") == "its set-up did not finish"


# Judging.


def did(*screens: str, end: str = "waiting", fault: str = "", **outputs: str) -> Ran:
    return Ran(
        tuple(tuple(screen.split("\n")) for screen in screens),
        end,
        tuple(outputs.items()),
        fault,
    )


OLD = did("menu", "one\ntwo", "bye", sent="a\nb\n")


def test_two_runs_with_no_difference_are_the_same():
    assert rebuild.judge(CASE, OLD, OLD) == Judged("a", "pay", Verdict.SAME)


@pytest.mark.parametrize(
    ("new", "found"),
    [
        (
            did("menu", "one\ntoo", "bye", sent="a\nb\n"),
            Difference("step 1", 2, "two", "too"),
        ),
        (
            did("Menu", "one\ntwo", "bye", sent="a\nb\n"),
            Difference("start", 1, "menu", "Menu"),
        ),
        (
            did("menu", "one\ntwo", sent="a\nb\n"),
            Difference("step 2", 1, "bye", None),
        ),
        (
            did("menu", "one\ntwo", "bye", end="exit 0", sent="a\nb\n"),
            Difference("end", 1, "waiting", "exit 0"),
        ),
        (
            did("menu", "one\ntwo", "bye", sent="a\nB\n"),
            Difference("sent", 2, "b", "B"),
        ),
        (
            did("menu", "one\ntwo", "bye", sent="a\nb"),
            Difference("sent", 3, "", None),
        ),
        (
            did("menu", "one\ntwo", "bye"),
            Difference("sent", 0, "it is there", None),
        ),
        (
            did("menu", "one\ntwo", "bye", sent="a\nb\n", more=""),
            Difference("more", 0, None, "it is there"),
        ),
    ],
)
def test_one_line_that_is_not_the_same_makes_a_case_different(new, found):
    judged = rebuild.judge(CASE, OLD, new)
    assert (judged.verdict, judged.differences) == (Verdict.DIFFERENT, (found,))


@pytest.mark.parametrize("fault", ["it crashed: x", "it did not finish"])
def test_two_that_both_hang_or_crash_are_not_the_same(fault):
    broken = replace(OLD, fault=fault)
    judged = rebuild.judge(CASE, broken, broken)
    assert judged == Judged("a", "pay", Verdict.BROKEN, note=f"the original: {fault}")


def test_a_rebuild_that_hangs_is_different_whatever_it_showed():
    judged = rebuild.judge(CASE, OLD, replace(OLD, fault="it did not finish"))
    assert (judged.verdict, judged.note) == (
        Verdict.DIFFERENT,
        "the rebuild: it did not finish",
    )


def test_a_case_that_ended_before_its_last_step_says_so():
    short = did("menu", "bye", end="exit 0")
    judged = rebuild.judge(CASE, short, short)
    assert judged.verdict is Verdict.SAME
    assert judged.note == "both ended after step 1 of 2"


TOO = did("menu", "one\ntoo", "bye", sent="a\nb\n")
WHY = ("It was misspelt.", "The owner")


@pytest.mark.parametrize(
    "decided",
    [
        Decided("step 1", *WHY),
        Decided("step 1", *WHY, line=2),
        Decided("step 1", *WHY, line=2, new="too"),
    ],
)
def test_a_difference_the_case_names_is_decided(decided):
    judged = rebuild.judge(replace(CASE, decided=(decided,)), OLD, TOO)
    assert (judged.verdict, judged.differences) == (Verdict.DECIDED, ())


@pytest.mark.parametrize(
    "decided",
    [
        Decided("step 2", *WHY),
        Decided("step 1", *WHY, line=1),
        Decided("step 1", *WHY, line=2, new="2"),
    ],
)
def test_a_decision_covers_only_what_it_names(decided):
    judged = rebuild.judge(replace(CASE, decided=(decided,)), OLD, TOO)
    assert judged.verdict is Verdict.DIFFERENT
    assert Difference("step 1", 2, "two", "too") in judged.differences


def test_a_decided_difference_that_is_not_there_makes_the_case_different():
    decided = Decided("step 1", *WHY, line=2)
    judged = rebuild.judge(replace(CASE, decided=(decided,)), OLD, OLD)
    assert judged.verdict is Verdict.DIFFERENT
    said = "decided by The owner, and not seen: It was misspelt."
    assert judged.differences == (Difference("step 1", 2, None, said),)


def test_the_count_has_each_verdict_of_each_intent_and_no_case():
    judged = [
        Judged("a", "pay", Verdict.SAME),
        Judged("b", "pay", Verdict.BROKEN),
        Judged("c", "pay", Verdict.SAME),
        Judged("d", "books", Verdict.DIFFERENT),
        Judged("e", "books", Verdict.DECIDED),
    ]
    assert rebuild.scores(judged) == (
        Score("books", (0, 1, 1, 0)),
        Score("pay", (2, 0, 0, 1)),
    )


def test_a_run_is_told_a_step_at_a_time_without_blank_rows():
    case = replace(CASE, steps=("1<ENTER>",))
    found = rebuild.told(case, did("menu\n\nend", "bye", sent="a\n", empty=""))
    assert found == (
        Told("start", 1, "menu"),
        Told("start", 3, "end"),
        Told("step 1", 0, "1<ENTER>"),
        Told("step 1", 1, "bye"),
        Told("sent", 1, "a"),
        Told("end", 1, "waiting"),
    )


# What a start is refused for.


@pytest.mark.parametrize(
    ("asked", "why"),
    [
        (Asked(True, record=True, from_record=True), "give one"),
        (Asked(True, hidden=True, hidden_inside=True), "inside the repository"),
        (Asked(True, hidden=True, record=True), "--hidden only counts"),
        (Asked(True, hidden=True, cases=True), "--hidden only counts"),
        (Asked(True, hidden=True, named=True), "--hidden names no case"),
        (Asked(False), "has no [old]"),
        (Asked(False, record=True), "has no [old]"),
    ],
)
def test_a_start_that_makes_no_sense_is_refused(asked, why):
    assert why in (rebuild.refusal(asked) or "")


@pytest.mark.parametrize(
    "asked",
    [
        Asked(True),
        Asked(True, record=True, cases=True),
        Asked(True, hidden=True),
        Asked(False, hidden=True, from_record=True),
        Asked(False, from_record=True, named=True),
    ],
)
def test_a_start_that_can_be_made_is_not_refused(asked):
    assert rebuild.refusal(asked) is None


# Recordings.


def test_a_recording_reads_back_as_it_was():
    given = rebuild.digest(CASE, ())
    old = replace(OLD, fault="it crashed: x")
    assert rebuild.read_recording(rebuild.recorded(old, given), given) == old


@pytest.mark.parametrize(
    "changed",
    [
        replace(CASE, steps=("1", "3")),
        replace(CASE, program="other"),
        replace(CASE, date=datetime.datetime(2017, 1, 1)),
        replace(CASE, files=(("a", "b"),)),
        replace(CASE, steps=None, input="1"),
    ],
)
def test_a_recording_of_a_case_that_has_changed_cannot_stand_for_it(changed):
    text = rebuild.recorded(OLD, rebuild.digest(CASE, ()))
    found = rebuild.read_recording(text, rebuild.digest(changed, ()))
    assert found.fault == "the case has changed since it was recorded"


def test_a_change_to_the_folder_a_case_starts_from_changes_the_case():
    first, second = (rebuild.digest(CASE, (("a", held),)) for held in (b"1", b"2"))
    assert first != second


def test_what_a_case_says_of_itself_can_change_and_leave_its_recording():
    told_ = replace(CASE, about="x", proves=(), decided=(Decided("end", *WHY),))
    assert rebuild.digest(told_, ()) == rebuild.digest(CASE, ())


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"given": "g"}'])
def test_a_recording_that_cannot_be_read_has_a_fault(text):
    assert rebuild.read_recording(text, "g").fault == "its recording cannot be read"


def test_a_case_with_no_recording_says_how_to_make_one():
    assert "--record" in rebuild.read_recording(None, "g").fault


def test_the_original_is_recorded_when_two_runs_agree():
    assert rebuild.repeated(CASE, OLD, OLD).verdict is Verdict.SAME
    differs = rebuild.repeated(CASE, OLD, TOO)
    assert (differs.verdict, len(differs.differences)) == (Verdict.DIFFERENT, 1)
    crashes = replace(OLD, fault="it crashed: x")
    assert rebuild.repeated(CASE, crashes, crashes).verdict is Verdict.BROKEN


# The check.


def requirement(id: str, standing: Standing = Standing.IN_FORCE) -> Requirement:
    return Requirement(id, "", None, None, None, (), (), standing, Progress.APPROVED)


KNOWN = (
    requirement("pay.R1"),
    requirement("pay.R2"),
    requirement("pay.R3", Standing.REPLACED),
    requirement("books.R1"),
)
SETTINGS = Settings(("pay",), Side("new"))
PROVES = Case("a", "", ("pay.R1", "pay.R2"))


def findings(settings=SETTINGS, cases=(PROVES,), prepared=()) -> list[str]:
    found = rebuild.check(settings, cases, KNOWN, prepared)
    return [f"{one.path}: {one.message}" for one in found]


def test_requirements_that_each_have_a_case_are_clean():
    assert findings() == []


def test_a_requirement_in_force_with_no_case_is_named():
    one = replace(PROVES, proves=("pay.R1",))
    assert findings(cases=(one,)) == [f"{rebuild.CASES}: no case proves pay.R2"]


def test_a_reason_stands_in_for_a_case():
    one = replace(PROVES, proves=("pay.R1",))
    excused = replace(SETTINGS, without_case=(("pay.R2", "A person looks."),))
    assert findings(excused, (one,)) == []


def test_a_reason_for_what_has_a_case_or_does_not_exist_is_reported():
    reasons = (("pay.R1", "x"), ("pay.R8", "x"))
    assert findings(replace(SETTINGS, without_case=reasons)) == [
        f"{rebuild.SETTINGS}: pay.R1 has a case, so it needs no reason",
        f"{rebuild.SETTINGS}: pay.R8 is not a requirement",
    ]


@pytest.mark.parametrize(
    ("case", "why"),
    [
        (Case("b", "", ()), "it proves no requirement"),
        (Case("b", "", ("pay.R7",)), "pay.R7 is not a requirement"),
        (Case("b", "", ("pay.R3",)), "pay.R3 is replaced"),
        (
            Case("b", "", ("books.R1",)),
            f"`intents` in {rebuild.SETTINGS} does not list books",
        ),
        (
            Case("b", "", ("pay.R1",), start="full"),
            f"there is no folder {rebuild.CASES}/start/full",
        ),
    ],
)
def test_what_a_case_gets_wrong_is_reported_against_its_file(case, why):
    assert findings(cases=(PROVES, case)) == [f"{rebuild.CASES}/b.toml: {why}"]


def test_a_folder_a_case_starts_from_that_is_there_is_no_finding():
    assert findings(cases=(replace(PROVES, start="full"),), prepared=("full",)) == []


def test_an_intent_the_settings_list_has_to_have_requirements():
    settings = replace(SETTINGS, intents=("pay", "pya"))
    assert findings(settings) == [f"{rebuild.SETTINGS}: 'pya' has no requirement"]
