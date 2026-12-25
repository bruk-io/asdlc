"""What an eval run records of its plugin, and when it refuses a copy."""

import pytest

from asdlc.domain.evals import incomplete_copy, plugin_version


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
