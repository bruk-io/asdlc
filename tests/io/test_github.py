"""What is read from GitHub, and the stand-in for `gh` the other tests use."""

import json
import subprocess

import pytest

from asdlc.io import files, git, github
from tests.conftest import (
    calls,
    held_pulls,
    item_row,
    pull_row,
    write_comments,
    write_pulls,
)
from tests.conftest import git as run_git

DRAFT = "task/claims/01-endpoint"
READY = "task/claims/02-panel"


def fake_gh(folder, monkeypatch, script: str) -> None:
    files.write_program(folder / "gh", f"#!/bin/sh\n{script}\n")
    monkeypatch.setenv("PATH", f"{folder}:/usr/bin:/bin")


def stand_in(gh, *args: str, input: str | None = None):
    """Run the stand-in as asdlc runs it."""
    return subprocess.run(
        [str(gh.program), *args], capture_output=True, text=True, input=input
    )


ROUTE = "repos/{owner}/{repo}/pulls"
LIST = ("api", "--paginate", f"{ROUTE}?state=open&per_page=100")


def comment(number: int) -> tuple[str, ...]:
    """Give the call that comments on a pull request, with the body on stdin."""
    route = f"repos/{{owner}}/{{repo}}/issues/{number}/comments"
    return ("api", "-X", "POST", route, "-F", "body=@-")


def create(branch: str, *fields: str, draft: bool = True) -> tuple[str, ...]:
    """Give the call that opens a pull request for a branch through REST."""
    kept = [word for field in fields for word in ("-f", field)]
    typed = ("-F", "draft=true") if draft else ()
    return ("api", "-X", "POST", ROUTE, "-f", f"head={branch}", *kept, *typed)


def test_open_pull_requests_are_read_through_gh(
    repository, tmp_path_factory, monkeypatch
):
    rows = '[{"head": {"ref": "task/claims/01-a"}}, {"head": {"ref": "spec/x"}}]'
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"echo '{rows}'")
    assert github.program(repository) == "gh"
    assert github.open_pulls(repository) == (
        ("task/claims/01-a", 0, "", False),
        ("spec/x", 0, "", False),
    )


def test_gh_failing_or_missing_is_no_answer_not_an_empty_one(
    repository, tmp_path_factory, monkeypatch
):
    folder = tmp_path_factory.mktemp("bin")
    fake_gh(folder, monkeypatch, "exit 1")
    assert github.open_pulls(repository) is None
    monkeypatch.setenv("PATH", str(tmp_path_factory.mktemp("empty")))
    assert github.open_pulls(repository) is None


def test_gh_is_asked_for_the_open_pull_requests_with_their_draft_and_link(
    repository, tmp_path_factory, monkeypatch
):
    folder = tmp_path_factory.mktemp("bin")
    fake_gh(folder, monkeypatch, f'echo "$*" > {folder}/asked\necho "[]"')
    assert github.open_pulls(repository) == ()
    assert (folder / "asked").read_text().strip() == (
        "api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100"
    )


def test_pages_printed_one_after_another_are_all_read(
    repository, tmp_path_factory, monkeypatch
):
    # gh 2.89.0 prints every page of `--paginate` as one array. A gh that prints
    # each page as an array of its own, back to back, is read as well.
    first = ", ".join(f'{{"head": {{"ref": "b/{n}"}}}}' for n in range(100))
    printed = f'[{first}][{{"head": {{"ref": "b/100"}}}}]\n[]'
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"echo '{printed}'")
    listed = github.open_pulls(repository)
    assert listed is not None
    assert [row[0] for row in listed] == [f"b/{n}" for n in range(101)]


@pytest.mark.parametrize("printed", ["[][", "[] {}", '[] "b/1"', "[] x"])
def test_pages_with_anything_but_an_array_after_them_are_no_answer(
    repository, tmp_path_factory, monkeypatch, printed
):
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"echo '{printed}'")
    assert github.open_pulls(repository) is None


def test_each_open_pull_request_is_a_branch_a_number_a_link_and_draft_or_not(
    remote, gh
):
    write_pulls(gh, pull_row(DRAFT, 7, draft=True), pull_row(READY, 12))
    assert github.open_pulls(remote) == (
        (DRAFT, 7, "https://example.invalid/pull/7", True),
        (READY, 12, "https://example.invalid/pull/12", False),
    )


def test_the_program_the_key_names_is_run_in_place_of_gh(
    remote, gh, tmp_path_factory, monkeypatch
):
    rows = '[{"head": {"ref": "from/the/path"}}]'
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"echo '{rows}'")
    write_pulls(gh, pull_row(DRAFT, 1, draft=True))

    assert github.program(remote) == str(gh.program)
    assert [row[0] for row in github.open_pulls(remote)] == [DRAFT]
    assert calls(gh)[-1][:2] == ["api", "--paginate"]

    run_git(remote, "config", "--unset", "asdlc.gh")
    assert [row[0] for row in github.open_pulls(remote)] == ["from/the/path"]


def test_a_program_the_key_names_that_is_missing_or_cannot_run_is_no_answer(remote, gh):
    gh.program.chmod(0o644)
    assert github.open_pulls(remote) is None
    run_git(remote, "config", "asdlc.gh", str(gh.program.parent / "no-such-program"))
    assert github.open_pulls(remote) is None


@pytest.mark.parametrize(
    "printed",
    [
        "not json",
        '{"head": {"ref": "a"}}',
        '[{"number": 3}]',
        '[{"head": "a"}]',
        '["task/claims/01-a"]',
    ],
)
def test_an_answer_that_is_not_the_list_asked_for_is_no_answer(
    repository, tmp_path_factory, monkeypatch, printed
):
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"echo '{printed}'")
    assert github.open_pulls(repository) is None


def test_the_stand_in_leaves_the_clones_working_tree_clean(remote, gh):
    assert github.open_pulls(remote) == ()
    stand_in(gh, *create(DRAFT))
    assert run_git(remote, "status", "--porcelain") == ""
    for kept in (gh.program, gh.pulls, gh.calls, gh.fail):
        assert files.inside(kept, remote) is None


def test_the_stand_in_opens_a_draft_and_prints_it_as_rest_does(remote, gh):
    body = "body=Builds\tthe task.\n\nR1\\R2\n"
    opened = stand_in(gh, *create(DRAFT, "base=main", "title=Task: the endpoint", body))
    assert opened.returncode == 0
    assert json.loads(opened.stdout) == pull_row(DRAFT, 1, draft=True)
    assert held_pulls(gh) == [pull_row(DRAFT, 1, draft=True)]
    assert github.open_pulls(remote) == (
        (DRAFT, 1, "https://example.invalid/pull/1", True),
    )

    second = stand_in(gh, *create(READY, "base=main", draft=False))
    assert json.loads(second.stdout)["html_url"] == "https://example.invalid/pull/2"
    assert held_pulls(gh) == [pull_row(DRAFT, 1, draft=True), pull_row(READY, 2)]

    again = stand_in(gh, *create(DRAFT))
    assert (again.returncode, "already open" in again.stderr) == (1, True)
    assert len(held_pulls(gh)) == 2


def test_the_stand_in_marks_a_pull_request_ready_and_a_draft_again(gh):
    write_pulls(gh, pull_row(DRAFT, 3, draft=True), pull_row(READY, 13, draft=True))

    assert stand_in(gh, "pr", "ready", "3").returncode == 0
    assert held_pulls(gh) == [pull_row(DRAFT, 3), pull_row(READY, 13, draft=True)]

    assert stand_in(gh, "pr", "ready", "3", "--undo").returncode == 0
    assert held_pulls(gh)[0] == pull_row(DRAFT, 3, draft=True)

    assert stand_in(gh, "pr", "ready", "1").returncode == 1
    assert held_pulls(gh)[1] == pull_row(READY, 13, draft=True)


def test_the_stand_in_takes_a_comment_from_stdin(gh):
    write_pulls(gh, pull_row(DRAFT, 3, draft=True))
    body = "## Checks\n\n`just check`\texit 0\n\n```\nC:\\path\n286 passed\n```\n"

    added = stand_in(gh, *comment(3), input=body)
    assert added.returncode == 0
    assert calls(gh) == [[*comment(3), body.rstrip("\n")]]
    assert held_pulls(gh) == [pull_row(DRAFT, 3, draft=True)]

    lost = stand_in(gh, *comment(4), input="late")
    assert (lost.returncode, "no open pull request 4" in lost.stderr) == (1, True)


def test_the_stand_in_records_each_call_on_one_line_with_its_arguments_as_given(gh):
    body = "Builds\tthe task.\n\nR1\\R2\\n\n"
    stand_in(gh, *LIST)
    stand_in(gh, *create(DRAFT, "title=", f"body={body}"))
    stand_in(gh, "pr", "ready", "1")

    assert gh.calls.read_text().count("\n") == 3
    assert calls(gh) == [
        list(LIST),
        list(create(DRAFT, "title=", f"body={body}")),
        ["pr", "ready", "1"],
    ]


@pytest.mark.parametrize("named", ["list", "create", "comment", "ready"])
def test_the_stand_in_fails_on_the_one_call_it_is_told_to(gh, named):
    write_pulls(gh, pull_row(READY, 1, draft=True))
    asked = {
        "list": LIST,
        "create": create(DRAFT),
        "comment": comment(1),
        "ready": ("pr", "ready", "1"),
    }
    gh.fail.write_text(f"{named}\n")

    for name, args in asked.items():
        done = stand_in(gh, *args, input="a comment")
        assert (done.returncode != 0) is (name == named), name
        assert ("told to fail" in done.stderr) is (name == named), name
    taken = zip(calls(gh), asked.values(), strict=True)
    assert [tuple(call[: len(args)]) for call, args in taken] == list(asked.values())

    gh.fail.unlink()
    assert stand_in(gh, *asked[named], input="").returncode == 0


def test_the_stand_in_answers_nothing_it_was_not_built_for(gh):
    for args in (
        ("pr", "merge", "1"),
        ("pr", "list"),
        ("pr", "create", "--draft", "--head", DRAFT),
        ("api", ROUTE),
        ("api", "--paginate", "--slurp", f"{ROUTE}?state=open&per_page=100"),
        ("api", "-X", "PATCH", f"{ROUTE}/1"),
        ("auth", "status"),
        ("pr",),
        (),
    ):
        done = stand_in(gh, *args)
        assert (done.returncode, done.stdout) == (1, ""), args
    assert held_pulls(gh) == []


def test_a_draft_is_opened_against_main_and_its_link_is_what_comes_back(remote, gh):
    body = "Builds `intent/claims/tasks/01-endpoint/task.md`.\n\n- claims.R1\n"
    opened = github.open_draft(remote, DRAFT, "Task: the endpoint", body)

    assert (opened.ok, opened.out, opened.err) == (
        True,
        "https://example.invalid/pull/1",
        "",
    )
    assert held_pulls(gh) == [pull_row(DRAFT, 1, draft=True)]
    assert calls(gh) == [
        [
            *("api", "-X", "POST", ROUTE),
            *("-f", "title=Task: the endpoint", "-f", f"head={DRAFT}"),
            *("-f", "base=main", "-f", f"body={body}", "-F", "draft=true"),
        ]
    ]


def test_a_draft_that_cannot_be_opened_gives_what_the_program_said(remote, gh):
    gh.fail.write_text("create\n")
    failed = github.open_draft(remote, DRAFT, "Task: the endpoint", "a body")
    assert (failed.ok, failed.out) == (False, "")
    assert failed.err == "gh stand-in: told to fail on create"

    run_git(remote, "config", "asdlc.gh", str(gh.program.parent / "no-such-program"))
    missing = github.open_draft(remote, DRAFT, "Task: the endpoint", "a body")
    assert (missing.ok, missing.out) == (False, "")
    assert "could not be run" in missing.err


@pytest.mark.parametrize(
    "printed", ["", "not json", "[]", '{"number": 1}', '{"html_url": ""}']
)
def test_a_program_that_opens_a_draft_and_prints_no_link_did_not_open_one(
    repository, tmp_path_factory, monkeypatch, printed
):
    fake_gh(tmp_path_factory.mktemp("bin"), monkeypatch, f"printf '%s' '{printed}'")
    opened = github.open_draft(repository, DRAFT, "Task: the endpoint", "a body")
    assert (opened.ok, opened.out, "no link" in opened.err) == (False, "", True)


def test_a_pull_request_is_marked_ready_and_made_a_draft_again(remote, gh):
    write_pulls(gh, pull_row(DRAFT, 3, draft=True))

    assert github.set_ready(remote, 3, ready=True).ok is True
    assert held_pulls(gh) == [pull_row(DRAFT, 3)]
    assert github.set_ready(remote, 3, ready=False).ok is True
    assert held_pulls(gh) == [pull_row(DRAFT, 3, draft=True)]
    assert calls(gh) == [["pr", "ready", "3"], ["pr", "ready", "3", "--undo"]]

    gone = github.set_ready(remote, 9, ready=True)
    assert (gone.ok, gone.err) == (False, "gh stand-in: no open pull request 9")


def test_a_comment_is_added_over_rest_with_its_body_on_stdin(gh, remote):
    write_pulls(gh, pull_row(DRAFT, 3, draft=True))
    body = "## Checks\n\n@not-a-file\n"

    assert github.comment(remote, 3, body).ok
    assert calls(gh) == [[*comment(3), body.rstrip("\n")]]


def test_a_comment_that_cannot_be_added_gives_what_the_program_said(gh, remote):
    gh.fail.write_text("comment\n")
    added = github.comment(remote, 3, "body")

    assert (added.ok, "told to fail" in added.err) == (False, True)


PULLS = """[{"number": 7, "head": {"ref": "task/a/01-x", "sha": "def"},
 "base": {"ref": "main"}, "user": {"login": "ann"},
 "created_at": "2026-01-01T00:00:00Z", "merged_at": "2026-01-01T01:00:00Z",
 "merge_commit_sha": "abc", "draft": false}]"""
TIMELINE = """[{"event": "committed", "sha": "s1", "parents": [{"sha": "s0"}],
 "committer": {"date": "2026-01-01T00:10:00Z"}},
 {"event": "ready_for_review", "created_at": "2026-01-01T00:20:00Z",
  "actor": {"login": "ann"}},
 {"event": "reviewed", "submitted_at": "2026-01-01T00:30:00Z",
  "user": {"login": "bo"}},
 {"event": "line-commented"}]"""
CHECKS = """{"total_count": 1, "check_runs": [{"id": 1, "name": "check",
 "conclusion": null, "started_at": "2026-01-01T00:21:00Z",
 "check_suite": {"id": 9}}]}"""
NEW_YEAR = 1767225600


@pytest.fixture
def answers(repository, tmp_path):
    """Stand in for `gh` with one file for each closed-history route."""
    folder = tmp_path / "answers"
    folder.mkdir()
    program = tmp_path / "gh"
    program.write_text(
        "#!/bin/sh\n"
        "for last; do :; done\n"
        'case "$last" in\n'
        f'  *check-runs*) exec cat "{folder}/checks" ;;\n'
        f'  *timeline*) exec cat "{folder}/timeline" ;;\n'
        f'  *state=closed*) exec cat "{folder}/pulls" ;;\n'
        f'  */pulls/7) exec cat "{folder}/pull" ;;\n'
        "esac\n"
        "exit 1\n"
    )
    program.chmod(0o755)
    run_git(repository, "config", "asdlc.gh", str(program))
    return folder


def test_closed_pull_requests_are_plain_rows(repository, answers):
    (answers / "pulls").write_text(PULLS)

    assert github.closed_pulls(repository) == (
        (
            7,
            "task/a/01-x",
            "ann",
            NEW_YEAR,
            NEW_YEAR + 3600,
            "abc",
            False,
            "main",
            "def",
        ),
    )


@pytest.mark.parametrize("missing", [("base", "ref"), ("head", "sha")])
def test_a_closed_pull_request_without_its_base_or_last_commit_is_no_answer(
    repository, answers, missing
):
    rows = json.loads(PULLS)
    outer, inner = missing
    del rows[0][outer][inner]
    (answers / "pulls").write_text(json.dumps(rows))

    assert github.closed_pulls(repository) == ""


def test_a_timeline_gives_each_dated_event_with_who_and_the_commit(repository, answers):
    (answers / "timeline").write_text(TIMELINE)

    assert github.timelines(repository, [7]) == {
        7: (
            ("committed", NEW_YEAR + 600, "", "s1", False, ("s0",)),
            ("ready_for_review", NEW_YEAR + 1200, "ann", "", False, ()),
            ("reviewed", NEW_YEAR + 1800, "bo", "", False, ()),
        )
    }


def test_check_runs_are_name_conclusion_and_start(repository, answers):
    (answers / "checks").write_text(CHECKS)

    assert github.check_runs(repository, ["s1"]) == {
        "s1": (("check", "", NEW_YEAR + 1260, 9),)
    }


def checks_page(total: int, *ids: int) -> str:
    """Give one page of check runs, each named and put in a suite for its `id`."""
    runs = [
        {
            "id": n,
            "name": f"c{n}",
            "conclusion": "success",
            "check_suite": {"id": 100 + n},
        }
        for n in ids
    ]
    return json.dumps({"total_count": total, "check_runs": runs})


def passed(*ids: int) -> tuple[tuple[str, str, int, int], ...]:
    return tuple((f"c{n}", "success", 0, 100 + n) for n in ids)


@pytest.mark.parametrize(
    "suite",
    [{}, {"check_suite": None}, {"check_suite": {}}, {"check_suite": {"id": "9"}}],
)
def test_a_check_run_with_no_integer_suite_is_no_answer(repository, answers, suite):
    runs = [
        {"id": 1, "name": "a", "check_suite": {"id": 9}},
        {"id": 2, "name": "b", **suite},
    ]
    (answers / "checks").write_text(json.dumps({"total_count": 2, "check_runs": runs}))

    assert github.check_runs(repository, ["s1"]) == {"s1": None}


@pytest.mark.parametrize(
    ("printed", "runs"),
    [
        (checks_page(3, 1, 2) + checks_page(3, 3), passed(1, 2, 3)),
        (checks_page(3, 1, 2) + "\n" + checks_page(3, 2, 3), passed(1, 2, 3)),
        (checks_page(0), ()),
    ],
)
def test_the_check_runs_of_every_page_are_given_each_once(
    repository, answers, printed, runs
):
    (answers / "checks").write_text(printed)

    assert github.check_runs(repository, ["s1"]) == {"s1": runs}


@pytest.mark.parametrize(
    "printed",
    [
        checks_page(3, 1, 2),
        # A run listed twice does not make up for the one that is missing.
        checks_page(3, 1, 2) + checks_page(3, 2),
        # Any page's count will do, not only the first or the last.
        checks_page(1, 1) + checks_page(3, 2),
        checks_page(3, 1) + checks_page(1, 2),
    ],
)
def test_fewer_check_runs_than_a_page_says_are_no_answer(repository, answers, printed):
    (answers / "checks").write_text(printed)

    assert github.check_runs(repository, ["s1"]) == {"s1": None}


@pytest.mark.parametrize(
    "later",
    [
        "x",
        "[]",
        '{"message": "Server Error"}',
        '{"total_count": 1}',
        '{"check_runs": []}',
        '{"total_count": "1", "check_runs": []}',
        '{"total_count": 1, "check_runs": {}}',
        '{"total_count": 1, "check_runs": ["a"]}',
        '{"total_count": 1, "check_runs": [{"name": "a"}]}',
        '{"total_count": 1, "check_runs": [{"id": "2"}]}',
    ],
)
def test_a_later_page_that_is_not_check_runs_is_no_answer(repository, answers, later):
    (answers / "checks").write_text(checks_page(1, 1) + later)

    assert github.check_runs(repository, ["s1"]) == {"s1": None}


def test_an_answer_with_no_page_of_check_runs_is_no_answer(repository, answers):
    (answers / "checks").write_text("\n")

    assert github.check_runs(repository, ["s1"]) == {"s1": None}


def test_closed_pull_requests_not_given_hand_back_what_was_said(repository, tmp_path):
    program = tmp_path / "failing-gh"
    program.write_text("#!/bin/sh\necho 'no known GitHub host' >&2\nexit 1\n")
    program.chmod(0o755)
    run_git(repository, "config", "asdlc.gh", str(program))

    assert github.closed_pulls(repository) == "no known GitHub host"


def test_an_answer_not_given_is_none_not_empty(repository, answers):
    assert "answers/pulls" in github.closed_pulls(repository)
    assert github.timelines(repository, [7]) is None
    assert github.check_runs(repository, ["s1"]) == {"s1": None}


def test_a_merge_lists_the_files_it_brought_to_main(repository):
    run_git(repository, "switch", "-q", "-c", "side")
    (repository / "a.py").write_text("x")
    run_git(repository, "add", "a.py")
    run_git(repository, "commit", "-q", "-m", "a")
    run_git(repository, "switch", "-q", "main")
    run_git(repository, "merge", "-q", "--no-ff", "--no-edit", "side")

    merged = git.merged_files(repository, "main")

    assert list(merged.values()) == [("a.py",)]


def test_a_merged_pull_request_is_its_branch_title_body_and_merge(repository, answers):
    (answers / "pull").write_text(
        '{"head": {"ref": "task/a/01-x"}, "title": "T", "body": null,'
        ' "merged_at": "2026-01-01T00:00:00Z", "merge_commit_sha": "abc"}'
    )

    assert github.merged_pull(repository, 7) == ("task/a/01-x", "T", "", "abc")
    (answers / "pull").write_text('{"merged_at": null, "merge_commit_sha": "abc"}')
    assert github.merged_pull(repository, 7) is None


INTENT = "repos/someone/thing/contents/intent?ref=main"
BRANCH = "repos/someone/thing/branches/main"
FOLDER = '[{"name": "claims", "type": "dir"}]'
FILE = '{"name": "intent", "type": "file"}'


def holds(root) -> bool | None:
    return github.holds_intent(root, "someone", "thing")


def test_a_main_with_an_intent_folder_holds_it(remote, gh):
    gh.intent.write_text(FOLDER)
    assert holds(remote) is True
    assert calls(gh) == [["api", INTENT]]


def test_a_file_named_intent_is_not_the_folder(remote, gh):
    gh.intent.write_text(FILE)
    assert holds(remote) is False
    assert calls(gh) == [["api", INTENT]]


def test_no_intent_on_a_main_that_can_be_read_is_a_no(remote, gh):
    gh.main.write_text('{"name": "main"}')
    assert holds(remote) is False
    assert calls(gh) == [["api", INTENT], ["api", BRANCH]]


def test_no_intent_and_a_main_that_cannot_be_read_is_not_known(remote, gh):
    assert holds(remote) is None
    assert calls(gh) == [["api", INTENT], ["api", BRANCH]]
    gh.main.write_text('{"name": "main"}')
    gh.fail.write_text("main\n")
    assert holds(remote) is None


def test_a_failure_that_is_not_a_404_is_not_known(remote, gh):
    gh.intent.write_text(FOLDER)
    gh.main.write_text('{"name": "main"}')
    gh.fail.write_text("intent\n")
    assert holds(remote) is None
    assert calls(gh) == [["api", INTENT]]


@pytest.mark.parametrize("printed", ["", "not json", "[]", '"intent"', "3"])
def test_an_answer_about_intent_that_cannot_be_read_is_not_known(remote, gh, printed):
    gh.intent.write_text(printed)
    assert holds(remote) is None


def test_an_answer_about_intent_that_is_not_text_is_not_known(remote, gh):
    gh.intent.write_bytes(b"\xff\xfe")
    assert holds(remote) is None


def test_no_program_leaves_it_not_known(remote, gh):
    run_git(remote, "config", "asdlc.gh", str(gh.program.parent / "no-such-program"))
    assert holds(remote) is None


def test_a_folder_that_is_not_there_leaves_it_not_known(tmp_path):
    assert holds(tmp_path / "gone") is None


@pytest.mark.parametrize(
    "name",
    ["", ".", "..", "a/b", "a b", "a?ref=x", "{owner}", "a#b", "a%2e", "a\n", "é"],
)
def test_a_name_that_cannot_be_one_part_of_a_route_runs_nothing(remote, gh, name):
    gh.intent.write_text(FOLDER)
    assert github.holds_intent(remote, name, "thing") is None
    assert github.holds_intent(remote, "someone", name) is None
    assert calls(gh) == []


def test_a_name_may_hold_dots_dashes_and_underscores(remote, gh):
    gh.intent.write_text(FOLDER)
    assert github.holds_intent(remote, "Some-one_2", ".github") is True
    assert calls(gh) == [["api", "repos/Some-one_2/.github/contents/intent?ref=main"]]


def test_an_open_pull_request_is_read_with_what_a_review_needs(remote, gh):
    mine = item_row("spec/claims", 7, "c7", title="Spec: a")
    theirs = item_row("plan/claims", 8, "c8", base="next", owner="other")
    gone = item_row("plan/b", 9, "c9")
    gone["head"]["repo"] = None
    write_pulls(gh, mine, theirs, gone)
    page = "https://example.invalid/pull"

    assert github.open_rows(remote) == (
        ("spec/claims", 7, f"{page}/7", False, "Spec: a", "main", "c7", False),
        ("plan/claims", 8, f"{page}/8", False, "", "next", "c8", True),
        ("plan/b", 9, f"{page}/9", False, "", "main", "c9", True),
    )


def test_open_pull_requests_with_something_missing_are_no_answer(remote, gh):
    write_pulls(gh, item_row("spec/claims", 7), pull_row("plan/claims", 8))
    assert github.open_rows(remote) is None
    gh.fail.write_text("list")
    assert github.open_rows(remote) is None


def test_comments_are_read_for_each_pull_request_or_not_at_all(remote, gh):
    write_comments(gh, 7, "first\nline", "second")
    link = "https://example.invalid/pull/7#"

    assert github.comments(remote, [7, 8]) == {
        7: (
            ("dana", 1767323045, "first\nline", f"{link}0"),
            ("dana", 1767323045, "second", f"{link}1"),
        ),
        8: (),
    }
    gh.fail.write_text("comments")
    assert github.comments(remote, [7]) is None
    assert github.comments(remote, []) == {}


def test_a_pull_requests_page_is_told_from_none_and_from_no_answer(remote, gh):
    write_pulls(gh, pull_row("spec/claims", 7))
    page = "https://example.invalid"

    assert github.page(remote) == page
    assert github.pull_pages(remote, [7, 8]) == {7: f"{page}/pull/7", 8: ""}
    gh.fail.write_text("pull")
    assert github.pull_pages(remote, [7]) == {7: None}
    gh.fail.write_text("page")
    assert github.page(remote) is None


@pytest.mark.parametrize("clean", [True, False, None])
def test_one_open_pull_request_is_read_with_whether_it_merges(remote, gh, clean):
    row = item_row("spec/claims", 7, clean=clean)
    write_pulls(gh, row, row | {"number": 8, "state": "closed"})

    assert github.open_row(remote, 7) == (github.open_rows(remote)[0], clean)
    assert github.open_row(remote, 8) is None
    assert github.open_row(remote, 9) is None
