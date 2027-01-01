"""The commands a person reviews documents with, on a real git repository."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from tests.conftest import git, item_row, write_comments, write_pulls


def run(*args: object):
    return CliRunner().invoke(cli, [str(arg) for arg in args])


def standing(root: Path) -> tuple[str, ...]:
    """Give what a command that reads must leave alone: files, HEAD and branches."""
    return (
        git(root, "status", "--porcelain", "--ignored"),
        git(root, "symbolic-ref", "HEAD"),
        git(root, "for-each-ref", "refs/heads"),
    )


def test_the_items_are_listed_with_their_state_and_the_checkout_is_left(remote, gh):
    write_pulls(
        gh,
        item_row("tasks/claims", 9, "c9", title="Tasks: a"),
        item_row("task/claims/01-endpoint", 8, "c8", title="code"),
        item_row("spec/late", 7, "c7", title="Spec: b"),
    )
    write_comments(gh, 7, "Say why.\n\nasdlc: sent back c7")
    before = standing(remote)
    listed = run("branch", "list", "--root", remote)

    assert listed.exit_code == 0
    assert listed.stdout.splitlines() == [
        "spec/late\tspec\tsent back\tSpec: b",
        "tasks/claims\ttasks\twaiting\tTasks: a",
    ]
    assert standing(remote) == before
    found = json.loads(run("branch", "list", "--json", "--root", remote).stdout)
    assert [(i["number"], i["state"]) for i in found] == [
        (7, "sent back"),
        (9, "waiting"),
    ]


def test_with_no_item_nothing_is_printed_and_it_succeeds(remote, gh):
    listed = run("branch", "list", "--root", remote)

    assert (listed.exit_code, listed.stdout, listed.stderr) == (0, "", "")


@pytest.mark.parametrize("fails", ["list", "comments"])
def test_no_answer_from_github_is_a_failure_and_not_an_empty_list(remote, gh, fails):
    write_pulls(gh, item_row("spec/late", 7))
    gh.fail.write_text(fails)
    for flags in ([], ["--json"]):
        listed = run("branch", "list", *flags, "--root", remote)
        assert (listed.exit_code, listed.stdout) == (1, "")
        assert "did not give" in listed.stderr
