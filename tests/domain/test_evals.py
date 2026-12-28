"""What an eval run records of its plugin, and when it refuses a copy."""

import pytest

from asdlc.domain import evals
from asdlc.domain.evals import (
    Checked,
    descendants,
    incomplete_copy,
    missing_refusal,
    plugin_version,
    program_names,
    untouched_refusal,
)


@pytest.mark.parametrize(
    ("commit", "recorded"),
    [("0123abc", "0123abc"), ("", "asdlc")],
    ids=["a commit", "none"],
)
def test_a_run_records_the_commit_and_otherwise_the_folders_name(commit, recorded):
    assert plugin_version("asdlc", commit) == recorded


WHOLE = ("abc\n", "abc commit\trefs/heads/main\n")


def test_a_whole_copy_is_not_refused():
    assert incomplete_copy(True, WHOLE, WHOLE) == ""


@pytest.mark.parametrize(
    ("connected", "source", "copy", "why"),
    [
        (False, WHOLE, WHOLE, "git fsck failed"),
        (True, WHOLE, (None, WHOLE[1]), "git rev-parse HEAD failed"),
        (True, WHOLE, (WHOLE[0], None), "git for-each-ref failed"),
        (True, (None, WHOLE[1]), (None, WHOLE[1]), "git rev-parse HEAD failed"),
        (True, WHOLE, ("def\n", WHOLE[1]), "git rev-parse HEAD printed"),
        (True, WHOLE, (WHOLE[0], ""), "git for-each-ref printed"),
    ],
    ids=["fsck", "no head", "no refs", "none in either", "other head", "other refs"],
)
def test_a_copy_that_lacks_history_is_refused(connected, source, copy, why):
    assert why in incomplete_copy(connected, source, copy)


PASSED = Checked("true", 0, "", "")
FAILED = Checked("false", 1, "", "")


def test_a_stopped_check_after_a_failing_one_refuses_and_is_named():
    stopped = Checked("just slow", -9, "it ran for more than 5 seconds", "waiting")

    assert untouched_refusal([FAILED, stopped]) == (
        "`just slow` on the untouched copy: it ran for more than 5 seconds: waiting"
    )


def test_a_check_that_could_not_start_refuses_and_is_named():
    unstarted = Checked("just check", None, "it could not be run: no sh", "")

    assert untouched_refusal([unstarted]) == (
        "`just check` on the untouched copy: it could not be run: no sh"
    )


def test_checks_that_all_pass_refuse():
    assert untouched_refusal([PASSED, PASSED]) == (
        "the checks already pass on the untouched copy"
    )


@pytest.mark.parametrize("status", [1, 127])
def test_a_check_that_fails_by_itself_does_not_refuse(status):
    assert untouched_refusal([PASSED, Checked("./made.sh", status, "", "")]) == ""


COPY = "/tmp/copy"


@pytest.mark.parametrize(
    "line",
    [
        "./made.sh",
        "bin/tool --check",
        "/tmp/copy/bin/tool",
        "/tmp/other/../copy/bin/tool",
        "-x",
        "$TOOL test",
        "/opt/$TOOL",
        "js*t test",
        "js?t test",
        "js[u]t test",
    ],
    ids=[
        "relative",
        "below a folder",
        "in the copy",
        "in the copy after ..",
        "a dash",
        "a variable",
        "a variable in a path",
        "a star",
        "a question mark",
        "a bracket",
    ],
)
def test_a_word_that_is_not_read_as_a_name_is_not_looked_up(line):
    assert program_names([line], COPY) == ()


@pytest.mark.parametrize(
    "path", ["/opt/jsut", "/tmp/copy/../jsut", "/tmp/copy-too/jsut"]
)
def test_a_missing_absolute_path_outside_the_copy_is_refused(path):
    named = program_names([f"{path} test"], COPY)

    assert missing_refusal(named, ()) == (
        f"`{path} test` names `{path}`, and there is no such program"
    )


@pytest.mark.parametrize(
    "checks",
    [
        ["true", "jsut test"],
        ["true && jsut test"],
        ["true || jsut test"],
        ["if false; then true; elif jsut; then true; fi"],
    ],
    ids=["a second check", "after &&", "after ||", "after elif"],
)
def test_a_missing_program_anywhere_in_the_checks_refuses(checks):
    refusal = missing_refusal(program_names(checks, COPY), {"true", "false"})

    assert refusal == f"`{checks[-1]}` names `jsut`, and there is no such program"


def test_programs_that_are_all_there_do_not_refuse():
    named = program_names(["true && false"], COPY)

    assert missing_refusal(named, {"true", "false"}) == ""


# As `ps -A -o pid=,ppid=` prints: 10 has two children, and one of them a child.
# 20 and its child are outside that tree.
PROCESSES = """\
    1     0
   13    11
   10     1
   11    10
   12    10
   20     1
   21    20
"""


def test_every_descendant_is_given_each_parent_before_its_children():
    assert descendants(PROCESSES, 10) == (11, 12, 13)


@pytest.mark.parametrize("pid", [13, 99], ids=["no child", "not listed"])
def test_a_process_with_no_children_has_no_descendants(pid):
    assert descendants(PROCESSES, pid) == ()


def test_a_line_that_cannot_be_read_is_passed_over():
    listing = "PID PPID\n\n11\nx 10\n12 10 7\n13 10\n"

    assert descendants(listing, 10) == (13,)


def test_a_circle_in_a_listing_gives_each_process_once():
    assert descendants("11 10\n10 11\n", 10) == (11,)


SET_UP = '{"type": "system", "subtype": "init", "model": "m"}'


def test_a_run_whose_program_did_not_run_is_refused():
    found = evals.cut_short("c", None, "it could not be run", (), 2.0)

    assert found == evals.Outcome("c", evals.Result.REFUSED, 0.0, "it could not be run")


@pytest.mark.parametrize(
    ("stopped", "lines", "why"),
    [
        ("too long", (SET_UP,), "too long"),
        ("", ("oh", "no"), "the run did not start: oh no"),
    ],
)
def test_a_run_stopped_or_never_set_up_fails_at_its_limit(stopped, lines, why):
    found = evals.cut_short("c", 1, stopped, lines, 2.0)

    assert (found.verdict, found.cost, found.why) == (evals.Result.FAILED, 2.0, why)


def test_a_run_that_ran_goes_on_to_be_judged_and_passes_with_no_reason():
    assert evals.cut_short("c", 0, "", (SET_UP,), 2.0) is None
    how = evals.Ended(True, 0.5, "", "m")
    assert evals.finished("c", how, 2.0) == evals.Outcome(
        "c", evals.Result.PASSED, 0.5, "", "m"
    )


def test_the_changed_files_of_a_run_leave_out_the_ignored_ones():
    before = {"a": "1", "b": "1", "same": "1"}
    after = {"b": "2", "same": "1", "new": "1", "cache": "1"}

    assert evals.added(before, after) == ("new", "cache")
    assert evals.changed_files(before, after, {"cache"}) == ("a", "b", "new")


def test_a_file_the_case_does_not_allow_is_named():
    assert evals.disallowed(("a",), ("a",)) == ""
    assert evals.disallowed(("b", "a"), ()) == (
        "it changed a, b, which the case does not allow"
    )


def test_a_failed_check_says_how_and_how_the_run_ended():
    assert evals.check_failure(evals.Checked("t", 0, "", "")) == ""
    assert evals.check_failure(evals.Checked("t", 2, "", "x")) == "`t` exited 2: x"
    assert evals.check_failure(evals.Checked("t", None, "slow", "")) == "`t` slow: "
    assert evals.with_error("why", "") == "why"
    assert evals.with_error("why", "boom") == "why; boom"
