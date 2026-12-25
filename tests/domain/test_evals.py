"""What an eval run records of its plugin, and when it refuses a copy."""

import pytest

from asdlc.domain.evals import (
    Checked,
    incomplete_copy,
    plugin_version,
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
