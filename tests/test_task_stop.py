"""`asdlc task stop`: what it does with git and the pull request.

What it decides is tested on plain data in `tests/domain/test_build.py`. The
tests here are for the merges, the checks, the push, the comment and the state
the pull request is left in. Each starts from a task that `asdlc task start`
started, on a clone whose `origin` is a bare repository on disk, with a stand-in
for `gh`, and reaches no network.
"""

import json

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from asdlc.domain.build import ROOM as COMMENT_ROOM
from asdlc.io.git import changed_since
from tests.conftest import (
    NARROW,
    UNREADABLE,
    calls,
    clone_of,
    commit_files,
    git,
    held_pulls,
    narrow_clone,
    pull_row,
    ran_without_traceback,
    second_clone,
    write_pulls,
)

ENDPOINT = "claims/01-endpoint"
BRANCH = f"task/{ENDPOINT}"
LINK = "https://example.invalid/pull/1"


def run(*args: object):
    return CliRunner().invoke(cli, [str(arg) for arg in args])


def stop(root, *flags: str):
    return run("task", "stop", ENDPOINT, *flags, "--root", root)


def build(root, **files: str) -> None:
    """Commit a change on the task's branch: `status` is `api/status.py`."""
    commit_files(
        root, {f"api/{name}.py": text for name, text in files.items()}, "build"
    )


def checks_on_main(root, lines: str) -> None:
    """Put a checks file on the remote's main, from another clone."""
    other = second_clone(root)
    commit_files(other, {".asdlc/checks": lines}, "new checks")
    git(other, "push", "-q", "origin", "main")


def comments(gh) -> list[str]:
    return [call[-1] for call in calls(gh) if "body=@-" in call]


def theirs(root, ref: str = BRANCH) -> str:
    return git(root.parent / "origin.git", "rev-parse", ref).strip()


def head(root) -> str:
    return git(root, "rev-parse", "HEAD").strip()


@pytest.fixture
def started(remote, gh):
    """A clone on the branch of a task that was started."""
    done = run("task", "start", ENDPOINT, "--root", remote)
    assert done.exit_code == 0, done.output
    return remote


def test_passing_checks_push_the_branch_comment_and_mark_it_ready(started, gh):
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 0, done.output
    assert done.stdout == f"{LINK}\tready\n"
    assert theirs(started) == head(started)
    assert held_pulls(gh)[0]["draft"] is False
    [comment] = comments(gh)
    for words in (head(started), "echo checked", "Exit status 0.", "\nchecked\n"):
        assert words in comment


def test_a_failing_check_makes_a_ready_pull_request_a_draft_again(started, gh):
    build(started, status="ok = True\n")
    assert stop(started).exit_code == 0
    checks_on_main(started, "false\necho still run\n")

    done = stop(started, "--json")

    assert done.exit_code == 1, done.output
    assert json.loads(done.stdout) == {"pull_request": LINK, "outcome": "draft"}
    assert held_pulls(gh)[0]["draft"] is True
    assert theirs(started) == head(started)
    assert "still run" in comments(gh)[-1]


def test_a_draft_that_stays_one_is_not_asked_to_become_one(started, gh):
    checks_on_main(started, "false\n")
    build(started, status="ok = True\n")

    assert stop(started).exit_code == 1
    assert [call for call in calls(gh) if call[:2] == ["pr", "ready"]] == []


def test_the_checks_are_those_on_main_and_not_the_branchs(started, gh):
    commit_files(started, {".asdlc/checks": "false\n"}, "other checks")

    done = stop(started)

    assert done.stdout == f"{LINK}\tready\n", done.output
    assert "echo checked" in comments(gh)[0]


@pytest.mark.parametrize("line", ["echo more >> api/status.py", "touch stray"])
def test_a_check_that_leaves_a_file_leaves_a_draft_that_names_it(started, gh, line):
    checks_on_main(started, f"{line}\n")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "changed or untracked" in comments(gh)[0]
    named = "stray" if "stray" in line else "api/status.py"
    assert f"\n{named}\n" in comments(gh)[0].split("changed or untracked")[1]


@pytest.mark.parametrize("draft", [True, False], ids=["draft", "ready"])
def test_a_git_status_that_fails_after_the_checks_stops_it(started, gh, draft):
    build(started, status="ok = True\n")
    if not draft:
        write_pulls(gh, pull_row(BRANCH, 1, draft=False))
    checks_on_main(started, "git config status.showUntrackedFiles bogus\n")
    before = theirs(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert done.stdout == ""
    assert "git could not tell what is uncommitted: " in done.stderr
    assert "status.showuntrackedfiles" in done.stderr.lower()
    assert (theirs(started), comments(gh)) == (before, [])
    assert held_pulls(gh)[0]["draft"] is draft
    assert [call for call in calls(gh) if call[:2] == ["pr", "ready"]] == []


def test_main_and_the_remotes_branch_are_merged_in_before_the_checks(started, gh):
    other = second_clone(started)
    git(other, "switch", "-q", BRANCH)
    commit_files(other, {"api/theirs.py": "x\n"}, "theirs")
    git(other, "push", "-q", "origin", BRANCH)
    git(other, "switch", "-q", "main")
    commit_files(other, {".asdlc/checks": "ls api\n"}, "list")
    git(other, "push", "-q", "origin", "main")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 0, done.output
    assert "status.py\ntheirs.py" in comments(gh)[0]
    assert theirs(started) == head(started)


def test_a_conflict_is_left_and_named_and_nothing_is_pushed(started, gh):
    other = second_clone(started)
    commit_files(other, {"api/status.py": "theirs\n"}, "theirs")
    git(other, "push", "-q", "origin", "main")
    build(started, status="mine\n")
    before = theirs(started)

    first = stop(started)
    again = stop(started)

    for done in (first, again):
        assert done.exit_code == 1, done.output
        assert done.stdout == "api/status.py\n"
    assert (theirs(started), comments(gh)) == (before, [])


@pytest.mark.parametrize("flags", [(), ("--json",), ("-q",)])
def test_a_denied_file_is_printed_and_nothing_is_pushed_or_merged(started, gh, flags):
    checks_on_main(started, "echo again\n")
    commit_files(started, {"intent/claims/spec.md": "changed\n"}, "spec")
    before, mine = theirs(started), head(started)

    done = stop(started, *flags)

    assert done.exit_code == 1, done.output
    assert done.stdout == ""
    assert (
        "deny\tintent/claims/spec.md\ta task changes its own plan and, when it must, "
        "its intent's plan. intent/claims/spec.md is another "
        "document, and changes on a branch of its own\n" in done.stderr
    )
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])


def test_a_document_whose_name_is_not_ascii_is_judged_by_the_guard(started, gh):
    changed = {"intent/claims/noté.md": "a note\n", "api/status.py": "ok = True\n"}
    commit_files(started, changed, "build")
    before, mine = theirs(started), head(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "deny\tintent/claims/noté.md\t" in done.stderr
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])


def test_a_name_that_is_not_utf_8_is_judged_by_the_guard(started, gh):
    (started / "api").mkdir(exist_ok=True)
    (started / "api/status.py").write_text("ok = True\n")
    git(started, "add", "api/status.py")
    # The surrogate reaches git as the byte 0xff, which macOS makes no file for.
    name = "intent/claims/bad\udcff.md"
    blob = git(started, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    git(started, "update-index", "--add", "--cacheinfo", f"100644,{blob},{name}")
    git(started, "commit", "-q", "-m", "build")
    # So that `git status` does not report the file that was never written.
    git(started, "update-index", "--skip-worktree", name)
    before, mine = theirs(started), head(started)

    done = stop(started)

    ran_without_traceback(done)
    assert done.exit_code == 1, done.output
    assert "deny\tintent/claims/bad\ufffd.md\t" in done.stderr
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])


def test_a_merge_on_main_with_a_name_that_is_not_utf_8_does_not_stop_it(started, gh):
    other = second_clone(started)
    base = head(other)
    # The surrogate reaches git as the byte 0xff, which macOS makes no file for.
    # A later commit takes the file away, so merging main in writes no such file.
    blob = git(other, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    entry = f"100644,{blob},api/bad\udcff.py"
    git(other, "update-index", "--add", "--cacheinfo", entry)
    tree = git(other, "write-tree").strip()
    side = git(other, "commit-tree", "-p", base, "-m", "side", tree).strip()
    parents = ("-p", base, "-p", side)
    made = git(other, "commit-tree", *parents, "-m", "merge side", tree).strip()
    removed = git(other, "commit-tree", "-p", made, "-m", "remove", f"{base}^{{tree}}")
    git(other, "push", "-q", "origin", f"{removed.strip()}:main")
    build(started, status="ok = True\n")

    done = stop(started)

    ran_without_traceback(done)
    assert done.exit_code == 0, done.output
    assert theirs(started) == head(started)


def test_a_closed_intent_is_not_pushed(started, gh):
    other = second_clone(started)
    commit_files(other, {"intent/claims/closed.md": "closed\n"}, "close")
    git(other, "push", "-q", "origin", "main")
    build(started, status="ok = True\n")
    before, mine = theirs(started), head(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "api/status.py" in done.stdout + done.stderr
    assert "is closed" in done.stdout + done.stderr
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])


def test_a_branch_that_changes_no_file_is_refused(started, gh):
    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "changes no file" in done.stderr
    assert comments(gh) == []


def test_a_diff_that_fails_before_main_is_merged_refuses_the_stop(started, gh):
    build(started, status="ok = True\n")
    other = second_clone(started)
    # The same files and no history in common, so the diff has no merge base.
    unrelated = git(other, "commit-tree", "-m", "unrelated", "HEAD^{tree}").strip()
    git(other, "push", "-q", "--force", "origin", f"{unrelated}:main")
    before, mine = theirs(started), head(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    for words in (f"'{BRANCH}'", "origin/main", "no merge base"):
        assert words in done.stderr
    assert "changes no file" not in done.stderr
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])
    assert held_pulls(gh)[0]["draft"] is True


def test_a_diff_that_fails_after_main_is_merged_runs_no_check(
    started, gh, tmp_path, monkeypatch
):
    ran = tmp_path / "ran"
    checks_on_main(started, f"touch '{ran}'\n")
    build(started, status="ok = True\n")
    before = theirs(started)
    # git has a merge base once main is merged in, so no repository fails only
    # this read: the first call is real and the next gives a failure.
    real, reads = changed_since, []

    def second_fails(*args):
        reads.append(args)
        return real(*args) if len(reads) == 1 else ((), "fatal: no merge base")

    monkeypatch.setattr("asdlc.io.git.changed_since", second_fails)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert len(reads) == 2
    for words in (f"'{BRANCH}'", "origin/main", "fatal: no merge base"):
        assert words in done.stderr
    assert "changes no file" not in done.stderr
    assert (theirs(started), comments(gh), ran.exists()) == (before, [], False)
    assert held_pulls(gh)[0]["draft"] is True


def test_an_untracked_file_refuses_the_stop(started, gh):
    build(started, status="ok = True\n")
    (started / "stray").write_text("x")
    before = theirs(started)

    done = stop(started)

    assert (done.exit_code, theirs(started), comments(gh)) == (1, before, [])
    assert "stray" in done.stderr


def test_a_commit_that_arrives_during_the_checks_stops_the_push(started, gh):
    other = second_clone(started)
    git(other, "switch", "-q", BRANCH)
    git(other, "commit", "-q", "--allow-empty", "-m", "late")
    third = started.parent / "third"
    git(started.parent, "clone", "-q", str(started.parent / "origin.git"), str(third))
    commit_files(third, {".asdlc/checks": f"git -C {other} push -q origin\n"}, "late")
    git(third, "push", "-q", "origin", "main")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "changed while the checks ran" in done.stderr
    assert comments(gh) == []


@pytest.mark.parametrize("lines", ["false\n", "true\n"])
def test_a_comment_that_cannot_be_added_never_marks_it_ready(started, gh, lines):
    checks_on_main(started, lines)
    build(started, status="ok = True\n")
    gh.fail.write_text("comment\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "comment could not be added" in done.stderr
    assert theirs(started) == head(started)
    assert held_pulls(gh)[0]["draft"] is True


def test_a_ready_pull_request_becomes_a_draft_when_its_failure_cannot_be_said(
    started, gh
):
    build(started, status="ok = True\n")
    assert stop(started).exit_code == 0
    checks_on_main(started, "false\n")
    gh.fail.write_text("comment\n")

    assert stop(started).exit_code == 1
    assert held_pulls(gh)[0]["draft"] is True


def test_a_pull_request_that_cannot_be_marked_says_to_do_it_on_github(started, gh):
    build(started, status="ok = True\n")
    gh.fail.write_text("ready\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "could not be marked ready" in done.stderr
    assert len(comments(gh)) == 1


def test_a_root_below_the_top_is_bad_usage(started, gh):
    build(started, status="ok = True\n")

    assert stop(started / "api").exit_code == 2


def test_a_branch_set_to_push_to_main_is_still_pushed_to_itself(started, gh):
    git(started, "config", "push.default", "upstream")
    git(started, "branch", "--set-upstream-to=origin/main")
    build(started, status="ok = True\n")
    main = theirs(started, "main")

    done = stop(started)

    assert done.exit_code == 0, done.output
    assert (theirs(started, "main"), theirs(started)) == (main, head(started))


def test_a_commit_made_while_the_checks_run_is_not_pushed(started, gh):
    checks_on_main(started, "git commit -q --allow-empty -m late\n")
    build(started, status="ok = True\n")
    before = theirs(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "a commit was made" in done.stderr
    assert (theirs(started), comments(gh)) == (before, [])


def test_a_branch_deleted_while_the_checks_run_is_not_brought_back(started, gh):
    origin = started.parent / "origin.git"
    checks_on_main(started, f"git -C {origin} update-ref -d refs/heads/{BRANCH}\n")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert git(origin, "branch", "--list", BRANCH) == ""
    assert comments(gh) == []


def test_one_marked_ready_while_a_failing_check_ran_is_made_a_draft(started, gh):
    checks_on_main(started, f"{gh.program} pr ready 1\nfalse\n")
    build(started, status="ok = True\n")

    assert stop(started).exit_code == 1
    assert held_pulls(gh)[0]["draft"] is True


def test_a_task_that_is_not_on_main_matches_nothing(started, gh):
    done = run("task", "stop", "claims/09-none", "--root", started)

    assert done.exit_code == 3, done.output


def test_a_fetch_that_fails_stops_it(started, gh):
    build(started, status="ok = True\n")
    git(started, "remote", "set-url", "origin", str(started.parent / "gone"))

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "could not fetch" in done.stderr
    assert comments(gh) == []


def test_a_check_that_fetches_cannot_let_the_push_write_over_a_new_commit(started, gh):
    other = started.parent / "second"  # the clone `checks_on_main` makes
    checks_on_main(started, f"git -C {other} push -q origin {BRANCH}; git fetch -q\n")
    git(other, "switch", "-q", BRANCH)
    git(other, "commit", "-q", "--allow-empty", "-m", "late")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert theirs(started) == head(other)
    assert comments(gh) == []


def their_commit_on_the_branch(root) -> str:
    """Push a commit to the task's branch from another clone, and give its id."""
    other = second_clone(root)
    git(other, "switch", "-q", BRANCH)
    commit_files(other, {"api/theirs.py": "x\n"}, "theirs")
    git(other, "push", "-q", "origin", BRANCH)
    return head(other)


@pytest.mark.parametrize("option", ["--no-commit", "--squash"])
def test_a_merge_that_makes_no_commit_does_not_write_over_theirs(started, gh, option):
    wanted = their_commit_on_the_branch(started)
    git(started, "config", f"branch.{BRANCH}.mergeoptions", option)
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert (theirs(started), comments(gh)) == (wanted, [])


def test_a_fetch_during_the_merges_cannot_widen_the_lease(started, gh):
    other = second_clone(started)
    git(other, "switch", "-q", BRANCH)
    git(other, "commit", "-q", "--allow-empty", "-m", "late")
    git(other, "switch", "-q", "main")
    commit_files(other, {"api/main.py": "x\n"}, "main moves")
    git(other, "push", "-q", "origin", "main")
    hook = started / ".git" / "hooks" / "post-merge"
    hook.write_text(
        f"#!/bin/sh\nunset GIT_DIR\ngit -C {other} push -q origin {BRANCH}\n"
        f"git -C {started} fetch -q\n"
    )
    hook.chmod(0o755)
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert theirs(started) == git(other, "rev-parse", BRANCH).strip()
    assert comments(gh) == []


def test_a_conflict_that_is_resolved_and_committed_lets_the_next_run_go_on(started, gh):
    other = second_clone(started)
    commit_files(other, {"api/status.py": "theirs\n"}, "theirs")
    git(other, "push", "-q", "origin", "main")
    build(started, status="mine\n")
    assert stop(started).exit_code == 1
    (started / "api" / "status.py").write_text("both\n")
    git(started, "add", "-A")

    staged = stop(started)
    git(started, "commit", "-q", "--no-edit")
    done = stop(started)

    assert staged.exit_code == 1, staged.output
    assert "Commit the merge" in staged.stderr
    assert done.exit_code == 0, done.output
    assert theirs(started) == head(started)


def test_a_branch_moved_back_after_the_merges_does_not_write_over_theirs(started, gh):
    wanted = their_commit_on_the_branch(started)
    other = started.parent / "second"
    git(other, "switch", "-q", "main")
    commit_files(other, {"api/main.py": "x\n"}, "main moves")
    git(other, "push", "-q", "origin", "main")
    build(started, status="ok = True\n")
    hook = started / ".git" / "hooks" / "post-merge"
    hook.write_text(
        "#!/bin/sh\nunset GIT_DIR\n"
        "git merge-base --is-ancestor origin/main HEAD || exit 0\n"
        "[ -e .git/once ] && exit 0\ntouch .git/once\n"
        f"git reset -q --hard {head(started)}\ngit merge -q --no-edit origin/main\n"
    )
    hook.chmod(0o755)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "would write over it" in done.stderr
    assert (theirs(started), comments(gh)) == (wanted, [])


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "home"
    folder.mkdir()
    monkeypatch.setenv("HOME", str(folder))
    return folder


def test_the_posted_output_holds_no_local_path(started, gh, home):
    checks_on_main(started, 'pwd -P; echo "$HOME/x"\n')
    build(started, status="ok = True\n")

    assert stop(started).exit_code == 0
    assert "\n<checkout>\n~/x\n" in comments(gh)[0]


def test_in_a_linked_worktree_the_main_checkout_has_its_own_name(remote, gh, home):
    tree = remote.parent / "tree"
    git(remote, "worktree", "add", "-q", "--detach", str(tree))
    assert run("task", "start", ENDPOINT, "--root", tree).exit_code == 0
    checks_on_main(remote, f'pwd -P; echo {remote}; echo "$HOME"\n')
    build(tree, status="ok = True\n")

    done = stop(tree)

    assert done.exit_code == 0, done.output
    assert "\n<checkout>\n<repository>\n~\n" in comments(gh)[0]


def test_long_output_message_and_commit_still_fit_in_a_comment(started, gh):
    checks_on_main(started, "seq 1 30000\n")
    plan = (started / "intent" / "claims" / "plan.md").read_text()
    changed = {"intent/claims/plan.md": plan + "\nMore.\n", "api/status.py": "x\n"}
    commit_files(started, changed, "why the plan changed\n\n" + "long " * 2000)

    done = stop(started, "--message", "m" * 10_000)

    assert done.exit_code == 0, done.output
    [comment] = comments(gh)
    assert len(comment) < 65_536
    for words in (
        "lines cut]",
        "\n30000\n",
        "`intent/claims/plan.md`",
        "why the plan changed",
        "m" * 10_000,
    ):
        assert words in comment


def test_a_long_last_line_with_no_newline_leaves_the_comment_whole(started, gh):
    checks_on_main(started, "seq 1 20000 | tr '\\n' ' '\n")
    build(started, status="ok = True\n")

    done = stop(started)

    assert done.exit_code == 0, done.output
    [comment] = comments(gh)
    assert "19999 20000 \n```" in comment
    assert "and the start of one" in comment
    assert len(comment) <= COMMENT_ROOM
    assert "the middle of this comment is cut" not in comment


def test_a_message_that_is_too_long_is_bad_usage_and_nothing_is_done(started, gh):
    build(started, status="ok = True\n")
    before = theirs(started)

    done = stop(started, "--message", "m" * 10_001)

    assert done.exit_code == 2, done.output
    assert (theirs(started), comments(gh)) == (before, [])


def test_a_home_that_is_a_symlink_is_replaced_under_both_names(
    started, gh, tmp_path, monkeypatch
):
    real = tmp_path.resolve() / "real"
    real.mkdir()
    link = tmp_path.resolve() / "link"
    link.symlink_to(real)
    monkeypatch.setenv("HOME", str(link))
    checks_on_main(started, f'echo "$HOME/a"; echo {real}/b\n')
    build(started, status="ok = True\n")

    assert stop(started).exit_code == 0
    assert "\n~/a\n~/b\n" in comments(gh)[0]


def test_a_comment_too_long_from_the_files_left_is_still_posted(started, gh):
    # 400 names of over 200 characters are more than a comment has room for.
    pad = "a" * 200
    checks_on_main(started, f"seq 1 400 | sed 's/^/{pad}-/' | xargs touch\n")
    build(started, status="ok = True\n")

    assert stop(started).exit_code == 1
    [comment] = comments(gh)
    assert "the middle of this comment is cut" in comment
    assert len(comment) <= COMMENT_ROOM


PANEL = "claims/02-panel"
PANEL_PLAN = {"intent/claims/tasks/02-panel/plan.md": "# Plan\n"}


def replan(root) -> None:
    """Commit a change to the intent's plan and nothing else."""
    plan = root / "intent" / "claims" / "plan.md"
    commit_files(root, {"intent/claims/plan.md": plan.read_text() + "\nMore.\n"}, "p")


def stop_panel(root):
    return run("task", "stop", PANEL, "--root", root)


@pytest.fixture
def panel(remote, gh):
    """A clone on the branch of a started task of size 8."""
    done = run("task", "start", PANEL, "--root", remote)
    assert done.exit_code == 0, done.output
    return remote


def test_a_plan_changed_alone_and_not_pushed_is_refused(started, gh):
    build(started, status="ok = True\n")
    replan(started)
    checks_on_main(started, "echo moved\n")
    before, mine = theirs(started), head(started)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert "changes the intent's plan.md" in done.stderr
    assert (theirs(started), head(started), comments(gh)) == (before, mine, [])


def test_the_same_commit_already_pushed_gives_a_draft_that_says_why(started, gh):
    build(started, status="ok = True\n")
    replan(started)
    git(started, "push", "-q", "origin", BRANCH)

    done = stop(started)

    assert done.exit_code == 1, done.output
    assert done.stdout == f"{LINK}\tdraft\n"
    assert "changes the intent's plan.md" in comments(gh)[0]


@pytest.mark.parametrize("pushed", [False, True])
def test_code_first_on_a_task_of_size_8_is_held_back(panel, gh, pushed):
    build(panel, panel="ok = True\n")
    if pushed:
        git(panel, "push", "-q", "origin", f"task/{PANEL}")

    done = stop_panel(panel)

    assert done.exit_code == 1, done.output
    assert bool(comments(gh)) is pushed
    assert held_pulls(gh)[0]["draft"] is True


def test_code_first_on_a_task_of_size_8_with_its_plan_on_main_is_ready(remote, gh):
    commit_files(remote, PANEL_PLAN, "plan")
    git(remote, "push", "-q", "origin", "main")
    done = run("task", "start", PANEL, "--root", remote)
    assert done.exit_code == 0, done.output
    build(remote, panel="ok = True\n")

    done = stop_panel(remote)

    assert done.exit_code == 0, done.output
    assert done.stdout == f"{LINK}\tready\n"
    assert held_pulls(gh)[0]["draft"] is False


def test_a_plan_alone_is_pushed_for_a_person_and_no_check_is_run(panel, gh):
    checks_on_main(panel, "touch ran\n")
    commit_files(panel, PANEL_PLAN, "plan")

    first = stop_panel(panel)
    commit_files(panel, {next(iter(PANEL_PLAN)): "# Plan\nRevised.\n"}, "revise")
    second = stop_panel(panel)

    for done in (first, second):
        assert done.exit_code == 0, done.output
        assert done.stdout == f"{LINK}\tplan\n"
    assert not (panel / "ran").exists()
    assert theirs(panel, f"task/{PANEL}") == head(panel)
    assert len(comments(gh)) == 2
    assert held_pulls(gh)[0]["draft"] is True


def test_a_merge_of_main_between_the_plan_and_the_code_is_passed_over(panel, gh):
    commit_files(panel, PANEL_PLAN, "plan")
    checks_on_main(panel, "echo moved\n")
    assert stop_panel(panel).exit_code == 0
    build(panel, panel="ok = True\n")

    done = stop_panel(panel)

    assert done.exit_code == 0, done.output
    assert done.stdout == f"{LINK}\tready\n"


def test_code_added_in_a_merge_commit_is_checked(panel, gh):
    commit_files(panel, PANEL_PLAN, "plan")
    checks_on_main(panel, "touch ran\n")
    git(panel, "fetch", "-q")
    git(panel, "merge", "-q", "--no-commit", "--no-ff", "origin/main")
    commit_files(panel, {"ui/panel.py": "ok = True\n"}, "merge")

    done = stop_panel(panel)

    assert "plan\n" not in done.stdout, done.output
    assert (panel / "ran").exists()


def test_a_plan_alone_on_a_ready_pull_request_makes_it_a_draft(panel, gh):
    commit_files(panel, PANEL_PLAN, "plan")
    write_pulls(gh, pull_row(f"task/{PANEL}", 1, draft=False))

    done = stop_panel(panel)

    assert done.stdout == f"{LINK}\tplan\n", done.output
    assert held_pulls(gh)[0]["draft"] is True


def test_an_unreadable_document_on_main_refuses_and_merges_and_pushes_nothing(
    started, gh
):
    build(started, status="ok = True\n")
    spec = "intent/claims/spec.md"
    other = second_clone(started)
    (other / spec).write_bytes(b"\xff\xfe")
    git(other, "commit", "-q", "-a", "-m", "a spec that is not UTF-8")
    git(other, "push", "-q", "origin", "main")
    before = (head(started), theirs(started))

    done = stop(started)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert f"Warning: {spec} at origin/main cannot be read" in done.stderr
    assert f"cannot be read on the remote's main: {spec}" in done.stderr
    assert (head(started), theirs(started)) == before
    assert comments(gh) == []
    assert held_pulls(gh)[0]["draft"] is True


@pytest.mark.parametrize("make", UNREADABLE)
def test_a_task_md_in_the_checkout_that_cannot_be_read_raises_nothing(remote, gh, make):
    # Ignored, so it is no uncommitted change: the stop only asks what is there.
    (remote / ".git" / "info" / "exclude").write_text("05-local/\n")
    make(remote / "intent" / "claims" / "tasks" / "05-local" / "task.md")

    done = run("task", "stop", "claims/05-local", "--root", remote)

    ran_without_traceback(done)
    assert done.exit_code == 3, done.output
    assert "no task 'claims/05-local' on the remote's main" in done.stderr


def move_on(root) -> tuple[str, str]:
    """Move main and the task's branch on from another clone; give both commits."""
    other = clone_of(root.parent / "origin.git", root.parent / "mover")
    commit_files(other, {"main.py": "moved = 1\n"}, "main moves on")
    git(other, "push", "-q", "origin", "main")
    git(other, "switch", "-q", BRANCH)
    commit_files(other, {"theirs.py": "theirs = 1\n"}, "theirs")
    git(other, "push", "-q", "origin", BRANCH)
    return theirs(root, "main"), theirs(root)


@pytest.fixture(params=NARROW)
def narrow(request, remote, gh):
    """A narrow clone on the branch of a task that was started in it."""
    clone = narrow_clone(remote, request.param)
    done = run("task", "start", ENDPOINT, "--root", clone)
    assert done.exit_code == 0, done.output
    return clone


def test_a_narrow_clone_stops_the_task_it_started(narrow, gh):
    build(narrow, status="ok = True\n")

    done = stop(narrow)

    assert done.exit_code == 0, done.output
    assert done.stdout == f"{LINK}\tready\n"
    assert theirs(narrow) == head(narrow)
    assert held_pulls(gh)[0]["draft"] is False
    assert "Exit status 0." in comments(gh)[0]


def test_a_stop_in_a_narrow_clone_merges_what_the_remote_gained(narrow, gh):
    build(narrow, status="ok = True\n")
    main, moved = move_on(narrow)

    done = stop(narrow)

    assert done.exit_code == 0, done.output
    assert done.stdout == f"{LINK}\tready\n"
    assert theirs(narrow) == head(narrow)
    for commit_ in (main, moved):
        git(narrow, "merge-base", "--is-ancestor", commit_, "HEAD")


def test_a_narrow_clone_is_refused_a_stop_once_the_branch_is_deleted(narrow, gh):
    build(narrow, status="ok = True\n")
    assert stop(narrow).exit_code == 0
    git(narrow.parent / "origin.git", "branch", "-q", "-D", BRANCH)

    done = stop(narrow)

    assert done.exit_code == 1, done.output
    assert "is not on the remote" in done.stderr
