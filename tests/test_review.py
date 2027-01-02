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
    task_text,
    write_checks,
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


def propose(
    remote: Path, gh, branch: str, texts: dict[str, str], *, owner: str = "o", **about
) -> str:
    """Open pull request 7, on a branch the `remote` clone has not got, and give its
    commit. That of another owner is, as on GitHub, at no branch of this one."""
    other = second_clone(remote)
    git(other, "switch", "-q", "-c", branch)
    commit_files(other, texts, "proposed")
    git(other, "push", "-q", "origin", "HEAD:refs/pull/7/head")
    if owner == "o":
        git(other, "push", "-q", "origin", branch)
    commit = git(other, "rev-parse", "HEAD").strip()
    write_pulls(gh, item_row(branch, 7, commit, owner=owner, **about))
    return commit


def show(remote: Path, branch: str) -> dict:
    return json.loads(run("branch", "show", branch, "--json", "--root", remote).stdout)


TASK = "intent/claims/tasks/0{}-b/task.md"


@pytest.mark.parametrize("owner", ["o", "fork"])
def test_an_item_gives_every_document_in_it_and_the_checkout_is_left(remote, gh, owner):
    texts = {TASK.format(n): task_text(1, "R1", 1, f"task {n}") for n in (3, 4)}
    commit = propose(remote, gh, "tasks/claims", texts, owner=owner, title="Tasks: a")
    write_checks(gh, ci="success", slow=None)
    write_comments(gh, 7, "Why two?\nI ask.")
    before = standing(remote)
    found = show(remote, "tasks/claims")

    assert standing(remote) == before
    assert (found["commit"], found["fork"]) == (commit, owner != "o")
    assert {d["path"]: d["text"] for d in found["documents"]} == texts
    assert [d["change"] for d in found["documents"]] == [None, None]
    assert all(d["spans"] for d in found["documents"])
    assert (found["other_files"], found["findings"]) == ([], [])
    assert found["checks"] == [
        {"name": "ci", "conclusion": "success"},
        {"name": "slow", "conclusion": None},
    ]
    assert found["blocked"] == ["the check 'slow' has not finished"]
    assert [(c["author"], c["text"]) for c in found["comments"]] == [
        ("dana", "Why two?\nI ask.")
    ]


def test_a_revision_gives_what_changed_since_the_branch_left_main(remote, gh):
    later = ACCEPTED[SPEC].replace("### R2: two", "### R2: two, or more")
    propose(remote, gh, "spec/claims", {SPEC: later, "app.py": "early\n"})
    found = show(remote, "spec/claims")

    [document] = found["documents"]
    assert document["text"] == later
    assert document["change"].splitlines()[-2:] == [
        "-### R2: two",
        "+### R2: two, or more",
    ]
    assert found["other_files"] == ["app.py"]


def test_an_item_gives_the_findings_document_check_gives(remote, gh):
    texts = {
        SPEC: ACCEPTED[SPEC].replace(
            "kind: spec", "kind: spec\npolicies: [here, gone]"
        ),
        ".asdlc/policies.md": "# Policies\n\n- here: dana\n- gone: dana\n",
        ".claude/skills/here/SKILL.md": "a skill\n",
    }
    propose(remote, gh, "spec/claims", texts)
    git(remote.parent / "second", "switch", "-q", "spec/claims")
    checked = run("document", "check", "--json", "--root", remote.parent / "second")
    found = show(remote, "spec/claims")["findings"]

    assert found == json.loads(checked.stdout)
    assert found


def test_an_item_as_text_is_a_field_per_line_then_each_text(remote, gh):
    later = ACCEPTED[SPEC].replace("one", "first")
    propose(remote, gh, "spec/claims", {SPEC: later}, title="Spec: a", clean=None)
    write_comments(gh, 7, "asdlc: sent back not-this-one")
    shown = run("branch", "show", "spec/claims", "--root", remote)
    fields, document, change, comment = shown.stdout.split("\n\n")

    assert shown.exit_code == 0
    assert "state\twaiting" in fields.splitlines()
    assert "cannot be merged\tGitHub has not said yet" in fields
    assert document == f"document\t{SPEC}\n{later}".rstrip("\n")
    assert change.startswith(f"change\t{SPEC}\n@@ ")
    assert comment.startswith("comment\tdana\t2026-01-02 03:04\nasdlc: sent back")


@pytest.mark.parametrize("name", ["spec/other", "task/claims/01-endpoint"])
def test_a_branch_that_is_no_item_matches_nothing(remote, gh, name):
    write_pulls(gh, item_row("task/claims/01-endpoint", 8))
    shown = run("branch", "show", name, "--root", remote)

    assert (shown.exit_code, shown.stdout) == (3, "")
    assert f"no documents wait on a branch '{name}'" in shown.stderr


@pytest.mark.parametrize("fails", ["list", "pull", "comments", "checks"])
def test_an_item_is_not_shown_when_github_gives_no_answer(remote, gh, fails):
    write_pulls(gh, item_row("spec/claims", 7))
    gh.fail.write_text(fails)
    shown = run("branch", "show", "spec/claims", "--json", "--root", remote)

    assert (shown.exit_code, shown.stdout) == (1, "")
    assert "did not give" in shown.stderr


def test_an_item_whose_commit_is_not_to_be_had_is_a_failure(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7, "c" * 40))
    shown = run("branch", "show", "spec/claims", "--root", remote)

    assert (shown.exit_code, shown.stdout) == (1, "")
    assert "could not fetch commit cccc" in shown.stderr


def merge(remote: Path, commit: str):
    flags = ("--merged", "--commit", commit, "--json", "--root", remote)
    return run("branch", "set", "spec/claims", *flags)


def merges(gh) -> list[list[str]]:
    return [call for call in calls(gh) if "PUT" in call]


def test_an_item_is_merged_at_the_commit_that_was_read(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7, "c7"))
    done = merge(remote, "c7")

    assert done.exit_code == 0
    assert json.loads(done.stdout)["merge"] == "merged"
    [asked] = merges(gh)
    assert asked[3:] == [
        "repos/{owner}/{repo}/pulls/7/merge",
        *("-f", "sha=c7", "-f", "merge_method=merge"),
    ]


@pytest.mark.parametrize(
    ("row", "checks", "why"),
    [
        ({"commit": "c8"}, {}, "its branch has moved since c7"),
        ({"clean": False}, {}, "it conflicts with main"),
        ({}, {"ci": "failure"}, "the check 'ci' ended as failure"),
    ],
)
def test_an_item_that_cannot_be_merged_is_left(remote, gh, row, checks, why):
    write_pulls(gh, item_row("spec/claims", 7, **({"commit": "c7"} | row)))
    write_checks(gh, **checks)
    done = merge(remote, "c7")

    assert (done.exit_code, done.stdout) == (1, "")
    assert f"nothing was merged: {why}" in done.stderr
    assert merges(gh) == []


def test_what_github_says_when_it_refuses_a_merge_is_passed_on(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7, "c7"))
    gh.fail.write_text("merge")
    done = merge(remote, "c7")

    assert (done.exit_code, done.stdout) == (1, "")
    assert "nothing was merged: gh stand-in: told to fail on merge" in done.stderr


def test_no_shorter_spelling_of_the_merge_flag_is_taken(remote, gh):
    flags = ("--merge", "--commit", "c7", "--root", remote)
    done = run("branch", "set", "spec/claims", *flags)

    assert done.exit_code == 2
