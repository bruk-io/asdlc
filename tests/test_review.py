"""The commands a person reviews documents with, on a real git repository."""

import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from tests.conftest import (
    ACCEPTED,
    calls,
    commit_files,
    git,
    item_row,
    pull_row,
    second_clone,
    write_comments,
    write_pulls,
)

SPEC = "intent/claims/spec.md"
LATER = "---\nkind: spec\n---\n# Spec: later\n### R1: one, as #7 did\n"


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


@pytest.fixture
def behind(remote: Path) -> Path:
    """The `remote` clone, with a spec on the remote's main it has not fetched."""
    other = second_clone(remote)
    commit_files(other, {SPEC: LATER}, "a later spec")
    git(other, "push", "-q", "origin", "main")
    return remote


def test_the_documents_listed_are_those_on_main_and_the_checkout_is_left(behind):
    (behind / "intent" / "claims" / "draft.md").write_text("mine\n")
    before = standing(behind)
    listed = run("document", "list", "--root", behind)

    assert listed.exit_code == 0
    assert f"{SPEC}\tspec\tlater" in listed.stdout.splitlines()
    assert len(listed.stdout.splitlines()) == len(ACCEPTED) - 1  # not the checks
    assert standing(behind) == before


def test_a_document_is_shown_as_it_is_on_main_and_the_checkout_is_left(behind):
    before = standing(behind)
    shown = run("document", "show", SPEC, "--root", behind)

    assert (shown.exit_code, shown.stdout) == (0, LATER)
    assert standing(behind) == before


def test_a_document_as_json_has_its_text_its_marks_and_its_links(behind, gh):
    write_pulls(gh, pull_row("spec/claims", 7))
    shown = run("document", "show", SPEC, "--json", "--root", behind)
    found = json.loads(shown.stdout)

    assert shown.stderr == ""
    assert (found["path"], found["text"]) == (SPEC, LATER)
    assert [(LATER[s["start"] : s["end"]], s["kind"]) for s in found["spans"]] == [
        ("---\nkind: spec\n---", "frontmatter"),
        ("### R1: one, as #7 did", "requirement-heading"),
        ("#7", "pull-request"),
    ]
    assert found["spans"][2]["target"] == {
        "document": None,
        "heading": None,
        "url": "https://example.invalid/pull/7",
    }


def test_a_file_on_main_is_linked_and_one_only_in_the_checkout_is_not(remote, gh):
    commit_files(remote, {"mine.py": ""}, "not pushed")
    text = "---\nkind: spec\n---\n# Spec: s\n`.asdlc/checks` and `mine.py`\n"
    other = second_clone(remote)
    commit_files(other, {SPEC: text}, "a later spec")
    git(other, "push", "-q", "origin", "main")
    found = json.loads(run("document", "show", SPEC, "--json", "--root", remote).stdout)

    assert [s["target"]["url"] for s in found["spans"] if s["target"]] == [
        "https://example.invalid/blob/main/.asdlc/checks"
    ]


def test_a_pull_request_that_is_not_there_is_no_link_and_no_warning(behind, gh):
    shown = run("document", "show", SPEC, "--json", "--root", behind)

    assert shown.stderr == ""
    assert [s["target"] for s in json.loads(shown.stdout)["spans"]] == [None, None]


@pytest.mark.parametrize("fails", ["page", "pull"])
def test_what_github_did_not_answer_for_is_no_link_and_is_said(behind, gh, fails):
    write_pulls(gh, pull_row("spec/claims", 7))
    gh.fail.write_text(fails)
    shown = run("document", "show", SPEC, "--json", "--root", behind)

    assert shown.exit_code == 0
    assert "some are not links" in shown.stderr
    assert [s["target"] for s in json.loads(shown.stdout)["spans"]] == [None, None]


def test_github_is_not_asked_when_no_links_are_printed(remote, gh):
    run("document", "show", SPEC, "--root", remote)
    run("document", "show", SPEC, "--json", "-q", "--root", remote)
    run("document", "list", "--json", "--root", remote)

    assert calls(gh) == []


@pytest.mark.parametrize("path", ["intent/gone/spec.md", "README.md", "/etc/passwd"])
def test_a_path_that_is_no_document_on_main_matches_nothing(remote, path):
    shown = run("document", "show", path, "--root", remote)

    assert (shown.exit_code, shown.stdout) == (3, "")
    assert f"no document '{path}' on main" in shown.stderr


def test_a_document_that_is_not_utf_8_is_named_and_fails(remote):
    (remote / SPEC).write_bytes(b"caf\xe9")
    git(remote, "commit", "-q", "-am", "not UTF-8")
    git(remote, "push", "-q", "origin", "main")

    listed = run("document", "list", "--root", remote)
    assert SPEC not in listed.stdout
    assert SPEC in listed.stderr
    shown = run("document", "show", SPEC, "--root", remote)
    assert (shown.exit_code, shown.stdout) == (1, "")
    assert SPEC in shown.stderr


def test_the_files_are_read_where_there_is_no_repository(example, tmp_path):
    root = tmp_path / "claims"
    shutil.copytree(example, root)
    path = run("document", "list", "-q", "--root", root).stdout.splitlines()[0]
    shown = run("document", "show", path, "--json", "--root", root)

    assert (shown.exit_code, shown.stderr) == (0, "")
    assert json.loads(shown.stdout)["text"] == (root / path).read_text()


def test_a_comment_is_posted_word_for_word(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7))
    words = "@file, `R1`\tand\n\n$(that) \\n"
    done = run("branch", "set", "spec/claims", "--message", words, "--root", remote)

    assert (done.exit_code, done.stdout) == (0, "https://example.invalid/pull/7\n")
    route = "repos/{owner}/{repo}/issues/7/comments"
    assert calls(gh)[-1][-4:] == [route, "-F", "body=@-", words]


def test_an_item_sent_back_is_listed_so_until_its_branch_has_a_new_commit(remote, gh):
    def state() -> str:
        listed = run("branch", "list", "--json", "--root", remote)
        return json.loads(listed.stdout)[0]["state"]

    write_pulls(gh, item_row("spec/claims", 7, "c7"))
    sent = ("--message", "Say why.", "--sent-back", "--json")
    done = run("branch", "set", "spec/claims", *sent, "--root", remote)
    posted = calls(gh)[-1][-1]
    write_comments(gh, 7, posted)

    assert json.loads(done.stdout)["sent_back"] == "c7"
    assert posted.startswith("Say why.\n")
    assert state() == "sent back"
    write_pulls(gh, item_row("spec/claims", 7, "c8"))
    assert state() == "waiting"


@pytest.mark.parametrize(
    ("name", "flags", "status"),
    [
        ("spec/claims", [], 2),
        ("spec/claims", ["--sent-back"], 2),
        ("spec/claims", ["--message", " "], 2),
        ("spec/other", ["--message", "why"], 3),
        ("task/claims/01-endpoint", ["--message", "why"], 3),
    ],
)
def test_what_is_refused_posts_nothing(remote, gh, name, flags, status):
    write_pulls(gh, item_row("spec/claims", 7), item_row("task/claims/01-endpoint", 8))
    done = run("branch", "set", name, *flags, "--root", remote)

    assert (done.exit_code, done.stdout) == (status, "")
    assert not any("POST" in call for call in calls(gh))


def test_what_github_says_when_it_refuses_a_comment_is_passed_on(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7))
    gh.fail.write_text("comment")
    done = run("branch", "set", "spec/claims", "--message", "why", "--root", remote)

    assert (done.exit_code, done.stdout) == (1, "")
    assert "told to fail on comment" in done.stderr
