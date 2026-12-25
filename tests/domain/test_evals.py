"""What an eval run records of the plugin it was given."""

import pytest

from asdlc.domain.evals import plugin_version


@pytest.mark.parametrize(
    ("commit", "recorded"),
    [("0123abc", "0123abc"), ("", "asdlc")],
    ids=["a commit", "none"],
)
def test_a_run_records_the_commit_and_otherwise_the_folders_name(commit, recorded):
    assert plugin_version("asdlc", commit) == recorded
