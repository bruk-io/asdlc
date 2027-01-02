import os
import signal
import subprocess
import time

import pytest

from asdlc.io import files, git
from tests.conftest import ACCEPTED, commit_files, second_clone
from tests.conftest import git as run_git


def test_what_git_knows_about_a_branch(repository):
    run_git(repository, "switch", "-q", "-c", "spec/claims")
    (repository / "intent" / "claims" / "spec.md").write_text("---\nkind: spec\n---\n")
    (repository / "app.py").write_text("print('too early')\n")
    run_git(repository, "add", "-A")
    run_git(repository, "commit", "-q", "-m", "spec and code")

    assert git.repository(repository / "intent") == repository
    assert git.base(repository) == "main"
    assert git.current_branch(repository) == "spec/claims"
    assert git.documents_on(repository, "main") == {"intent/claims/intent.md"}
    changed = ("app.py", "intent/claims/spec.md")
    assert git.changed_since(repository, "main") == (changed, None)


def test_a_clone_cut_to_one_commit_is_shallow_and_a_full_one_is_not(
    repository, tmp_path_factory
):
    clone = tmp_path_factory.mktemp("shallow") / "clone"
    url = repository.as_uri()
    run_git(repository, "clone", "-q", "--depth", "1", url, str(clone))

    assert not git.is_shallow(repository)
    assert git.is_shallow(clone)


def test_a_folder_outside_any_repository(tmp_path):
    assert git.repository(tmp_path) is None
    assert git.base(tmp_path) is None
    assert git.git_folder(tmp_path) is None


def test_git_has_its_own_folder_where_there_is_no_work_tree(repository):
    assert git.repository(repository / ".git") is None
    assert git.git_folder(repository / ".git") == repository / ".git"
    assert git.git_folder(repository / "intent") == repository / ".git"


def test_document_texts_are_paths_from_the_root_with_their_text(repository):
    assert files.document_texts(repository) == (
        (("intent/claims/intent.md", "---\nkind: intent\nauthor: a\n---\n"),),
        (),
    )


def test_where_a_path_sits(repository, tmp_path):
    new = repository / "src" / "deep" / "app.py"
    assert files.nearest_folder(new) == repository
    assert files.inside(new, repository) == "src/deep/app.py"
    assert files.inside(tmp_path.parent / "elsewhere.md", repository) is None


def test_a_branch_is_made_from_main_and_switched_to(repository):
    assert git.create_branch(repository, "spec/claims", "main").ok
    assert git.current_branch(repository) == "spec/claims"
    assert git.has_branch(repository, "spec/claims") is True
    assert not git.create_branch(repository, "spec/claims", "main").ok


def test_changes_are_read_from_a_named_branch_not_only_the_current_one(repository):
    run_git(repository, "switch", "-q", "-c", "spec/claims")
    (repository / "app.py").write_text("x = 1\n")
    run_git(repository, "add", "-A")
    run_git(repository, "commit", "-q", "-m", "code")
    run_git(repository, "switch", "-q", "main")
    assert git.changed_since(repository, "main") == ((), None)
    assert git.changed_since(repository, "main", "spec/claims") == (("app.py",), None)


def test_a_diff_with_no_merge_base_gives_no_files_and_what_git_printed(repository):
    run_git(repository, "switch", "-q", "--orphan", "site")
    commit_files(repository, {"index.html": "hello\n"}, "site")
    files_changed, said = git.changed_since(repository, "main", "site")
    assert files_changed == ()
    assert "no merge base" in said


def test_a_diff_of_a_name_git_cannot_resolve_gives_no_files_and_what_git_printed(
    repository,
):
    files_changed, said = git.changed_since(repository, "main", "spec/nowhere")
    assert files_changed == ()
    assert "spec/nowhere" in said


def test_files_that_only_main_changed_are_not_the_branchs_changes(repository):
    run_git(repository, "switch", "-q", "-c", "spec/claims")
    commit_files(repository, {"app.py": "x = 1\n"}, "code")
    run_git(repository, "switch", "-q", "main")
    commit_files(repository, {"newer.py": "y = 2\n"}, "main moves on")
    assert git.changed_since(repository, "main", "spec/claims") == (("app.py",), None)


def test_a_moved_document_is_listed_where_it_left_as_well_as_where_it_went(
    repository,
):
    run_git(repository, "switch", "-q", "-c", "archive/claims")
    (repository / "archive").mkdir()
    run_git(repository, "mv", "intent", "archive/intent")
    run_git(repository, "commit", "-q", "-m", "archive")
    moved = ("archive/intent/claims/intent.md", "intent/claims/intent.md")
    assert git.changed_since(repository, "main") == (moved, None)


def test_a_program_is_written_where_git_runs_hooks_from(repository):
    hook = git.hooks_folder(repository) / "pre-push"
    assert hook.parent == repository / ".git" / "hooks"
    assert files.read_text(hook) is None
    files.write_program(hook, "#!/bin/sh\n")
    assert files.read_text(hook) == "#!/bin/sh\n"
    assert hook.stat().st_mode & 0o111


def test_branches_and_merges_are_read_from_git(repository):
    run_git(repository, "switch", "-q", "-c", "task/claims/01-a")
    (repository / "app.py").write_text("x = 1\n")
    run_git(repository, "add", "-A")
    run_git(repository, "commit", "-q", "-m", "code")
    run_git(repository, "switch", "-q", "main")
    assert git.branches(repository) == {"main", "task/claims/01-a"}
    assert git.merges(repository, "main") == ()
    subject = "Merge pull request #4 from o/task/claims/01-a"
    run_git(repository, "merge", "-q", "--no-ff", "-m", subject, "task/claims/01-a")
    assert git.merges(repository, "main") == ((subject, ("app.py",)),)


def test_a_branch_is_within_a_ref_when_no_ref_of_it_holds_more(remote):
    def ahead(branch):
        run_git(remote, "switch", "-q", "-c", branch, "main")
        commit_files(remote, {f"{branch}.py": "x = 1\n"}, branch)
        run_git(remote, "switch", "-q", "main")

    for branch in ("here", "there"):
        ahead(branch)
    run_git(remote, "push", "-q", "origin", "there", "main:level")
    run_git(remote, "branch", "-q", "-D", "there")
    run_git(remote, "branch", "-q", "level", "main")

    within = git.branches_within(remote, "origin/main")

    assert {"main", "level"} <= within
    assert not {"here", "there"} & within
    # A local branch with work counts, whatever the remote has it at.
    run_git(remote, "switch", "-q", "level")
    commit_files(remote, {"more.py": "x = 1\n"}, "more")
    assert "level" not in git.branches_within(remote, "origin/main")
    assert git.branches_within(remote, "no-such-ref") == frozenset()


def test_each_merge_on_the_line_comes_with_its_subject_and_files(repository):
    run_git(repository, "switch", "-q", "-c", "change/small")
    run_git(repository, "switch", "-q", "-c", "side")
    commit_files(repository, {"app.py": "x = 1\n"}, "code")
    run_git(repository, "switch", "-q", "change/small")
    run_git(repository, "merge", "-q", "--no-ff", "-m", "inside the branch", "side")
    commit_files(repository, {"intent/small/plan.md": "plan\n"}, "plan")
    run_git(repository, "switch", "-q", "main")
    assert git.merges(repository, "main") == ()
    subject = "Merge pull request #4 from o/change/small"
    run_git(repository, "merge", "-q", "--no-ff", "-m", subject, "change/small")
    run_git(repository, "switch", "-q", "-c", "change/removal")
    run_git(repository, "rm", "-q", "app.py")
    run_git(repository, "commit", "-q", "-m", "remove")
    run_git(repository, "switch", "-q", "main")
    removal = "Merge branch 'change/removal'"
    run_git(repository, "merge", "-q", "--no-ff", "-m", removal, "change/removal")

    assert git.merges(repository, "main") == (
        (removal, ("app.py",)),
        (subject, ("app.py", "intent/small/plan.md")),
    )


def test_a_merge_gives_a_name_that_is_not_utf_8_with_the_byte_replaced(repository):
    base = run_git(repository, "rev-parse", "HEAD").strip()
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    # The surrogate reaches git as the byte 0xff, which macOS makes no file for,
    # so the merge commit is written from the index.
    entry = f"100644,{blob},api/bad\udcff.py"
    run_git(repository, "update-index", "--add", "--cacheinfo", entry)
    tree = run_git(repository, "write-tree").strip()
    side = run_git(repository, "commit-tree", "-p", base, "-m", "side", tree).strip()
    parents = ("-p", base, "-p", side)
    made = run_git(repository, "commit-tree", *parents, "-m", "merge side", tree)
    run_git(repository, "update-ref", "refs/heads/main", made.strip())

    assert git.merges(repository, "main") == (("merge side", ("api/bad\ufffd.py",)),)


def show_a_signature_on_head(repository, checker):
    """Give the last commit a signature header, and git a program to check it with.

    Nothing is signed: the header is a dummy, and the program only prints a line,
    as a real one does for git to show.
    """
    checker.write_text("#!/bin/sh\necho 'checked a signature' >&2\n")
    checker.chmod(0o755)
    header, _, message = run_git(repository, "cat-file", "commit", "HEAD").partition(
        "\n\n"
    )
    signature = "-----BEGIN PGP SIGNATURE-----\n dummy\n -----END PGP SIGNATURE-----"
    made = subprocess.run(
        ["git", "-C", str(repository), "hash-object", "-t", "commit", "-w", "--stdin"],
        input=f"{header}\ngpgsig {signature}\n\n{message}",
        capture_output=True,
        text=True,
        check=True,
    )
    run_git(repository, "reset", "-q", "--hard", made.stdout.strip())
    run_git(repository, "config", "gpg.program", str(checker))
    run_git(repository, "config", "log.showSignature", "true")


def test_a_signature_git_is_set_to_show_is_no_file_of_a_merge(repository):
    for name in ("first", "second"):
        run_git(repository, "switch", "-q", "-c", name, "main")
        commit_files(repository, {f"{name}.py": "x = 1\n"}, name)
        run_git(repository, "switch", "-q", "main")
        run_git(repository, "merge", "-q", "--no-ff", "-m", name, name)
        if name == "first":
            show_a_signature_on_head(repository, repository / ".git" / "checker")
    # Git does print the line when it is not told otherwise.
    assert "checked a signature" in run_git(repository, "log", "--format=%s", "main")

    assert git.merges(repository, "main") == (
        ("second", ("second.py",)),
        ("first", ("first.py",)),
    )
    assert sorted(git.merged_files(repository, "main").values()) == [
        ("first.py",),
        ("second.py",),
    ]


def test_the_commits_a_ref_holds_include_merges_and_what_they_brought(repository):
    for branch in ("merged", "left"):
        run_git(repository, "switch", "-q", "-c", branch, "main")
        commit_files(repository, {f"{branch}.py": "x = 1\n"}, branch)
    run_git(repository, "switch", "-q", "main")
    run_git(repository, "merge", "-q", "--no-ff", "-m", "merge it", "merged")

    held = git.commit_ids(repository, "main")

    def tip(ref):
        return run_git(repository, "rev-parse", ref).strip()

    assert {tip("main"), tip("merged")} <= held
    assert tip("left") not in held


def test_switching_to_a_branch_that_exists(repository):
    git.create_branch(repository, "spec/claims", "main")
    assert git.switch(repository, "main").ok
    assert git.current_branch(repository) == "main"
    assert not git.switch(repository, "nothing").ok


def test_a_new_file_is_written_once(repository):
    path = repository / "intent" / "new" / "intent.md"
    assert files.write_new(path, "first") is True
    assert files.write_new(path, "second") is False
    assert path.read_text() == "first"


def test_an_empty_commit_changes_no_file_and_leaves_what_is_staged(repository):
    run_git(repository, "config", "user.name", "t")
    run_git(repository, "config", "user.email", "t@example.com")
    run_git(repository, "switch", "-q", "-c", "intent/new")
    (repository / "staged.py").write_text("x = 1\n")
    run_git(repository, "add", "staged.py")
    assert git.ahead(repository, "main") == 0

    assert git.commit_empty(repository, "Start intent new") is True

    assert git.ahead(repository, "main") == 1
    assert run_git(repository, "log", "-1", "--format=%s").strip() == "Start intent new"
    assert git.changed_since(repository, "main") == ((), None)
    assert run_git(repository, "diff", "--cached", "--name-only").strip() == "staged.py"


def test_an_empty_commit_is_refused_when_git_cannot_tell_who_commits(
    repository, monkeypatch
):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    run_git(repository, "config", "user.useConfigOnly", "true")
    assert git.commit_empty(repository, "Start intent new") is False
    assert git.ahead(repository, "main") == 0


def test_a_setting_is_read_from_gits_configuration_and_is_empty_when_not_set(
    repository,
):
    assert git.setting(repository, "asdlc.gh") == ""
    run_git(repository, "config", "asdlc.gh", "/somewhere/with a space/gh")
    assert git.setting(repository, "asdlc.gh") == "/somewhere/with a space/gh"


def test_a_repository_knows_whether_it_has_a_remote(repository, remote):
    assert git.has_remote(repository) is False
    assert git.has_remote(remote) is True


def test_a_fetch_brings_in_what_another_clone_pushed_and_prunes_what_it_deleted(
    remote,
):
    other = second_clone(remote)
    run_git(other, "push", "-q", "origin", "main:task/claims/01-endpoint")
    assert git.remote_branches(remote) == {"main"}

    assert git.fetch(remote) is True
    assert git.remote_branches(remote) == {"main", "task/claims/01-endpoint"}

    run_git(other, "push", "-q", "origin", ":task/claims/01-endpoint")
    assert git.fetch(remote) is True
    assert git.remote_branches(remote) == {"main"}


def test_a_fetch_that_cannot_reach_the_remote_says_so(remote):
    run_git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    assert git.fetch(remote) is False


def refuse_origin_main(clone, when="true"):
    """Have git refuse an update of `origin/main` in a clone, when `when` holds."""
    hook = clone / ".git" / "hooks" / "reference-transaction"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(
        "#!/bin/sh\n"
        '[ "$1" = prepared ] || exit 0\n'
        "grep -q ' refs/remotes/origin/main$' || exit 0\n"
        f"if {when}; then exit 1; fi\n"
    )
    hook.chmod(0o755)


def move_main(remote):
    """Push a commit to the remote's main from another clone, and give its id."""
    other = second_clone(remote)
    commit_files(other, {"api/status.py": "status = 'ok'\n"}, "the endpoint")
    run_git(other, "push", "-q", "origin", "main")
    return git.head(other)


def test_a_fetch_that_is_refused_once_is_tried_again(remote):
    theirs = move_main(remote)
    # `mkdir` succeeds only the first time, so only the first update is refused.
    refuse_origin_main(remote, when="mkdir .git/refused 2>/dev/null")

    assert git.fetch(remote) is True
    assert (remote / ".git" / "refused").is_dir()
    assert git.commit_at(remote, "origin/main") == theirs


def test_a_fetch_that_is_refused_every_time_says_so(remote):
    before = git.commit_at(remote, "origin/main")
    move_main(remote)
    refuse_origin_main(remote)

    assert git.fetch(remote) is False
    assert git.commit_at(remote, "origin/main") == before


def test_a_fetch_gives_up_at_its_limit(remote, monkeypatch):
    run_git(remote, "remote", "set-url", "origin", "ssh://nowhere.invalid/claims.git")
    monkeypatch.setenv("GIT_SSH_COMMAND", "sh -c 'sleep 5'")
    began = time.monotonic()
    assert git.fetch(remote, limit=0.5) is False
    assert time.monotonic() - began < 4


def test_documents_are_read_at_a_ref_and_not_from_the_working_tree(remote):
    (remote / "intent" / "claims" / "spec.md").write_text("changed, not committed\n")
    read, _ = git.document_texts_at(remote, "origin/main")
    documents = sorted(path for path in ACCEPTED if path.endswith(".md"))
    assert [path for path, _ in read] == documents
    assert dict(read)["intent/claims/spec.md"] == ACCEPTED["intent/claims/spec.md"]


def test_each_document_at_a_ref_has_the_text_a_read_of_its_file_gives(remote):
    tasks = "intent/claims/tasks"
    odd = {
        f"{tasks}/03-empty/task.md": "",
        f"{tasks}/04-cut-short/task.md": "---\nkind: task\n---\n# No end",
        f"{tasks}/05-windows/task.md": "---\r\nkind: task\r\n---\r\ncaf\u00e9\r\n",
    }
    notes = {"intent/claims/notes.txt": "not a document\n"}
    commit_files(remote, odd | notes, "three odd documents, and one file that is none")

    read, unreadable = git.document_texts_at(remote, "main")

    assert (read, unreadable) == files.document_texts(remote)
    assert len(read) == 8
    assert [dict(read)[path] for path in odd] == [
        "",
        "---\nkind: task\n---\n# No end",
        "---\nkind: task\n---\ncaf\u00e9\n",
    ]


def test_a_submodule_named_like_a_document_is_left_out_and_the_rest_are_whole(remote):
    # It sorts between two documents, so git answers `missing` in mid-batch.
    entry = f"160000,{'1' * 40},intent/claims/linked.md"
    run_git(remote, "update-index", "--add", "--cacheinfo", entry)
    run_git(remote, "commit", "-q", "-m", "a submodule named like a document")

    read, _ = git.document_texts_at(remote, "main")

    documents = {path: ACCEPTED[path] for path in ACCEPTED if path.endswith(".md")}
    assert dict(read) == documents
    assert [path for path, _ in read] == sorted(documents)


def test_documents_below_a_prefix_come_with_paths_from_that_prefix(remote):
    intent = "---\nkind: intent\nauthor: a\n---\n"
    commit_files(remote, {"examples/demo/intent/x/intent.md": intent}, "an example")
    assert git.document_texts_at(remote, "main", "examples/demo/") == (
        (("intent/x/intent.md", intent),),
        (),
    )
    assert git.document_texts_at(remote, "origin/main", "examples/demo/") == ((), ())
    assert git.document_texts_at(remote, "no-such-ref") == ((), ())


def test_a_file_at_a_ref_that_is_not_utf8_is_handed_back_beside_the_others(remote):
    # It sorts between two documents, so it is in mid-batch.
    (remote / "intent" / "claims" / "notes.md").write_bytes(b"caf\xe9\n")
    run_git(remote, "add", "-A")
    run_git(remote, "commit", "-q", "-m", "a file that is not UTF-8")

    read, unreadable = git.document_texts_at(remote, "main")

    assert unreadable == (("intent/claims/notes.md", "not-utf-8"),)
    documents = {path: ACCEPTED[path] for path in ACCEPTED if path.endswith(".md")}
    assert dict(read) == documents


def test_a_file_is_read_at_a_ref_and_is_none_when_the_ref_has_none(remote):
    (remote / ".asdlc" / "checks").write_text("true\n")
    assert git.file_at(remote, "origin/main", ".asdlc/checks") == "echo checked\n"
    assert git.file_at(remote, "origin/main", ".asdlc/nothing") is None
    assert git.file_at(remote, "origin/no-such-branch", ".asdlc/checks") is None


def test_a_file_at_a_ref_is_told_apart_as_text_not_utf8_or_not_there(remote):
    (remote / "notes.md").write_bytes(b"caf\xe9\n")
    run_git(remote, "add", "-A")
    run_git(remote, "commit", "-q", "-m", "a file that is not UTF-8")

    assert git.utf8_at(remote, "main", ".asdlc/checks") == ("echo checked\n", False)
    assert git.utf8_at(remote, "main", "notes.md") == (None, True)
    assert git.utf8_at(remote, "main", "nothing.md") == (None, False)


def test_a_clean_checkout_has_nothing_uncommitted(remote):
    assert git.uncommitted(remote) == ((), None)


def test_what_is_uncommitted_is_changed_staged_and_untracked_and_not_ignored(remote):
    (remote / ".git" / "info" / "exclude").write_text("scratch/\n")
    (remote / "scratch").mkdir()
    (remote / "scratch" / "notes.txt").write_text("ignored\n")
    (remote / "intent" / "claims" / "spec.md").write_text("changed\n")
    (remote / "a new file.py").write_text("x = 1\n")
    (remote / "staged.py").write_text("y = 2\n")
    run_git(remote, "add", "staged.py")
    run_git(remote, "mv", "intent/claims/plan.md", "intent/claims/moved.md")
    run_git(remote, "rm", "-q", ".asdlc/checks")

    paths, said = git.uncommitted(remote)

    assert said is None
    assert sorted(paths) == [
        ".asdlc/checks",
        "a new file.py",
        "intent/claims/moved.md",
        "intent/claims/spec.md",
        "staged.py",
    ]


def test_an_untracked_file_is_listed_when_the_user_hides_untracked_files(remote):
    run_git(remote, "config", "status.showUntrackedFiles", "no")
    (remote / ".git" / "info" / "exclude").write_text("scratch/\n")
    (remote / "scratch").mkdir()
    (remote / "scratch" / "notes.txt").write_text("ignored\n")
    (remote / "a new file.py").write_text("x = 1\n")

    assert git.uncommitted(remote) == (("a new file.py",), None)


def test_a_git_status_that_fails_is_not_an_empty_answer(remote):
    run_git(remote, "config", "status.showUntrackedFiles", "bogus")
    (remote / "a new file.py").write_text("x = 1\n")

    paths, said = git.uncommitted(remote)

    assert paths == ()
    assert said is not None
    assert "status.showuntrackedfiles" in said.lower()


def test_a_position_is_the_branch_or_the_commit_and_the_checkout_goes_back_to_it(
    remote,
):
    assert git.position(remote) == "main"
    assert git.switch_new(remote, "task/claims/01-endpoint", "origin/main").ok
    assert git.switch_back(remote, "main") is True
    assert git.current_branch(remote) == "main"

    commit = run_git(remote, "rev-parse", "HEAD").strip()
    run_git(remote, "switch", "-q", "--detach", "main")
    assert git.position(remote) == commit
    run_git(remote, "switch", "-q", "task/claims/01-endpoint")
    assert git.switch_back(remote, commit) is True
    assert (git.current_branch(remote), git.position(remote)) == ("", commit)
    assert git.switch_back(remote, "no-such-branch") is False


def test_a_new_branch_takes_no_upstream_and_one_from_create_branch_takes_main(remote):
    assert git.switch_new(remote, "task/claims/01-endpoint", "origin/main").ok
    assert git.current_branch(remote) == "task/claims/01-endpoint"
    assert git.setting(remote, "branch.task/claims/01-endpoint.merge") == ""
    assert not git.switch_new(remote, "task/claims/01-endpoint", "origin/main").ok

    assert git.create_branch(remote, "spec/other", "origin/main").ok
    assert git.setting(remote, "branch.spec/other.merge") == "refs/heads/main"


def test_a_local_branch_is_deleted_merged_or_not(remote):
    git.switch_new(remote, "task/claims/01-endpoint", "origin/main")
    commit_files(remote, {"api/status.py": "x = 1\n"}, "not merged anywhere")
    assert git.delete_branch(remote, "task/claims/01-endpoint") is False
    git.switch(remote, "main")
    assert git.delete_branch(remote, "task/claims/01-endpoint") is True
    assert git.has_branch(remote, "refs/heads/task/claims/01-endpoint") is False
    assert git.delete_branch(remote, "task/claims/01-endpoint") is False


def test_a_branch_that_is_not_checked_out_is_moved_to_a_commit(repository):
    was = run_git(repository, "rev-parse", "main").strip()
    run_git(repository, "switch", "-q", "-c", "spec/claims")
    commit_files(repository, {"app.py": "x = 1\n"}, "code")
    added = run_git(repository, "rev-parse", "HEAD").strip()

    assert git.move_branch(repository, "spec/claims", was) is False
    assert git.commit_at(repository, "spec/claims") == added

    run_git(repository, "switch", "-q", "main")
    assert git.move_branch(repository, "spec/claims", was) is True
    assert git.commit_at(repository, "spec/claims") == was
    assert git.current_branch(repository) == "main"


@pytest.mark.parametrize("checked_out", [False, True], ids=["elsewhere", "on it"])
def test_a_branch_is_put_at_a_ref_and_loses_the_upstream_it_had(
    remote, checked_out: bool
):
    branch = "task/claims/01-endpoint"
    run_git(remote, "branch", "--track", branch, "origin/main")
    other = second_clone(remote)
    commit_files(other, {"app.py": "x = 1\n"}, "main moves on")
    run_git(other, "push", "-q", "origin", "main")
    run_git(remote, "fetch", "-q", "origin")
    if checked_out:
        run_git(remote, "switch", "-q", branch)

    assert git.switch_at(remote, branch, "origin/main").ok

    assert git.current_branch(remote) == branch
    assert git.commit_at(remote, branch) == git.commit_at(remote, "origin/main")
    assert (remote / "app.py").read_text() == "x = 1\n"
    assert git.setting(remote, f"branch.{branch}.merge") == ""
    # A branch with no upstream is put there too, and a ref that is not there
    # is refused.
    assert git.switch_at(remote, branch, "origin/main").ok
    assert not git.switch_at(remote, branch, "origin/nothing").ok


def test_the_checked_out_branch_is_moved_unless_a_change_would_be_lost(repository):
    was = run_git(repository, "rev-parse", "HEAD").strip()
    commit_files(repository, {"app.py": "x = 1\n"}, "code")
    added = run_git(repository, "rev-parse", "HEAD").strip()

    # A change to the file the move would take away is not written over.
    (repository / "app.py").write_text("x = 2\n")
    assert git.move_checkout(repository, was) is False
    assert git.commit_at(repository, "main") == added
    assert (repository / "app.py").read_text() == "x = 2\n"

    run_git(repository, "restore", "app.py")
    (repository / "notes.txt").write_text("not committed\n")
    assert git.move_checkout(repository, was) is True
    assert git.current_branch(repository) == "main"
    assert git.commit_at(repository, "main") == was
    assert not (repository / "app.py").exists()
    assert (repository / "notes.txt").read_text() == "not committed\n"


def test_each_worktrees_branch_is_listed_with_its_folder(remote):
    tree = remote.parent / "tree"
    loose = remote.parent / "loose"
    run_git(remote, "worktree", "add", "-q", "-b", "worktree-one", str(tree), "main")
    run_git(remote, "worktree", "add", "-q", "--detach", str(loose), "main")
    assert git.checked_out(remote) == {"main": remote, "worktree-one": tree}
    assert git.checked_out(tree) == git.checked_out(remote)
    assert git.held_elsewhere(remote) == {"worktree-one": str(tree)}
    assert git.held_elsewhere(tree) == {"main": str(remote)}


def test_a_claiming_push_answers_with_a_star_only_when_it_made_the_branch(remote):
    branch = "task/claims/01-endpoint"
    other = second_clone(remote)
    for clone in (remote, other):
        git.switch_new(clone, branch, "origin/main")
        commit_files(clone, {"who.txt": f"{clone.name}\n"}, "Start")

    # The line a push prints for the branch is flag, refs, summary, with tabs
    # between. The flag is what says whether the push made the branch.
    refs = f"refs/heads/{branch}:refs/heads/{branch}"

    first = git.push_claim(remote, branch)
    assert first.ok is True
    assert first.out.splitlines()[1] == f"*\t{refs}\t[new branch]"
    assert git.setting(remote, f"branch.{branch}.merge") == f"refs/heads/{branch}"

    again = git.push_claim(remote, branch)
    assert again.ok is True
    assert again.out.splitlines()[1] == f"=\t{refs}\t[up to date]"

    late = git.push_claim(other, branch)
    assert late.ok is False
    assert late.out.splitlines()[1].startswith(f"!\t{refs}\t[rejected]")
    kept = run_git(remote.parent / "origin.git", "rev-parse", branch)
    assert kept == run_git(remote, "rev-parse", "HEAD")


def test_a_claiming_push_leaves_a_branch_the_remote_already_has_even_one_behind(
    remote,
):
    branch = "task/claims/01-endpoint"
    origin = remote.parent / "origin.git"
    run_git(second_clone(remote), "push", "-q", "origin", f"main:{branch}")
    there = run_git(origin, "rev-parse", branch)
    git.switch_new(remote, branch, "origin/main")
    git.commit_empty(remote, "Start task claims/01-endpoint")

    late = git.push_claim(remote, branch)

    assert late.ok is False
    assert late.out.splitlines()[1].startswith("!\t")
    assert run_git(origin, "rev-parse", branch) == there


def test_of_two_clones_that_move_one_kept_branch_one_push_is_taken(remote):
    branch = "task/claims/01-endpoint"
    origin = remote.parent / "origin.git"
    run_git(remote, "push", "-q", "origin", f"main:{branch}")
    kept = run_git(origin, "rev-parse", branch).strip()
    other = second_clone(remote)
    for clone in (remote, other):
        git.switch_new(clone, branch, "origin/main")
        commit_files(clone, {"who.txt": f"{clone.name}\n"}, "Start")

    first = git.push_claim(remote, branch, kept)
    late = git.push_claim(other, branch, kept)

    refs = f"refs/heads/{branch}:refs/heads/{branch}"
    assert first.ok is True
    assert first.out.splitlines()[1].startswith(f" \t{refs}\t")
    assert late.ok is False
    assert late.out.splitlines()[1].startswith(f"!\t{refs}\t[rejected]")
    assert run_git(origin, "rev-parse", branch).strip() == git.head(remote)


def test_a_branch_is_deleted_from_the_remote_only_while_it_is_at_the_commit_given(
    remote,
):
    branch = "task/claims/01-endpoint"
    origin = remote.parent / "origin.git"
    git.switch_new(remote, branch, "origin/main")
    git.commit_empty(remote, "Start task claims/01-endpoint")
    mine = git.head(remote)
    assert mine == run_git(remote, "rev-parse", "HEAD").strip()
    git.push_claim(remote, branch)

    other = second_clone(remote)
    run_git(other, "switch", "-q", branch)
    commit_files(other, {"api/status.py": "x = 1\n"}, "someone else's work")
    run_git(other, "push", "-q", "origin", branch)
    theirs = run_git(other, "rev-parse", "HEAD").strip()

    assert git.delete_remote(remote, branch, mine) is False
    assert run_git(origin, "rev-parse", branch).strip() == theirs

    assert git.delete_remote(remote, branch, theirs) is True
    assert run_git(origin, "branch", "--list", branch) == ""
    assert git.delete_remote(remote, branch, theirs) is False


def test_a_push_to_a_remote_that_is_gone_says_so_and_answers_nothing(remote):
    git.switch_new(remote, "task/claims/01-endpoint", "origin/main")
    run_git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    pushed = git.push_claim(remote, "task/claims/01-endpoint")
    assert (pushed.ok, pushed.out) == (False, "")
    assert "gone.git" in pushed.err


def test_the_remote_gives_the_commit_it_has_a_branch_at(remote):
    branch = "task/claims/01-endpoint"
    git.switch_new(remote, branch, "origin/main")
    git.commit_empty(remote, "Start task claims/01-endpoint")
    git.push_claim(remote, branch)

    assert git.remote_branch(remote, branch) == git.head(remote)


def test_a_branch_the_remote_has_not_is_empty_even_when_a_longer_ref_ends_like_it(
    remote,
):
    branch = "task/claims/01-endpoint"
    assert git.remote_branch(remote, branch) == ""

    run_git(remote, "push", "-q", "origin", f"main:refs/heads/a/refs/heads/{branch}")

    assert git.remote_branch(remote, branch) == ""


def test_a_branch_another_clone_pushed_is_found_without_a_fetch(remote):
    branch = "task/claims/01-endpoint"
    other = second_clone(remote)
    git.switch_new(other, branch, "origin/main")
    commit_files(other, {"who.txt": "other\n"}, "Start")
    git.push_claim(other, branch)

    assert git.remote_branch(remote, branch) == git.head(other)
    assert branch not in git.remote_branches(remote)


def test_a_remote_that_cannot_be_asked_gives_no_answer_for_a_branch(remote):
    run_git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))

    assert git.remote_branch(remote, "main") is None


def test_the_commits_of_a_range_come_oldest_first_with_their_files_and_no_merges(
    remote,
):
    git.switch_new(remote, "task/claims/01-endpoint", "origin/main")
    assert git.commits(remote, "origin/main..HEAD") == ()
    git.commit_empty(remote, "Start task claims/01-endpoint")
    commit_files(
        remote, {"api/status.py": "x = 1\n", "api/caf\u00e9 one.py": ""}, "the endpoint"
    )
    run_git(remote, "switch", "-q", "main")
    commit_files(remote, {"README.md": "claims\n"}, "on main")
    run_git(remote, "switch", "-q", "task/claims/01-endpoint")
    run_git(remote, "merge", "-q", "--no-ff", "-m", "Merge main", "main")

    found = git.commits(remote, "origin/main..HEAD")
    assert {subject: changed for _, subject, changed in found} == {
        "Start task claims/01-endpoint": (),
        "the endpoint": ("api/caf\u00e9 one.py", "api/status.py"),
        "on main": ("README.md",),
    }
    assert len(found) == 3
    subjects = [subject for _, subject, _ in found]
    assert subjects.index("Start task claims/01-endpoint") < subjects.index(
        "the endpoint"
    )
    for id, subject, _ in found:
        assert run_git(remote, "log", "-1", "--format=%s", id).strip() == subject
    assert git.commits(remote, "no-such-ref..HEAD") == ()


def test_a_commit_gives_a_name_that_is_not_utf_8_with_the_byte_replaced(repository):
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    # The surrogate reaches git as the byte 0xff, which macOS makes no file for.
    entry = f"100644,{blob},intent/claims/bad\udcff.md"
    run_git(repository, "update-index", "--add", "--cacheinfo", entry)
    run_git(repository, "commit", "-q", "-m", "a name that is not UTF-8")

    [(_, _, changed)] = git.commits(repository, "HEAD~1..HEAD")
    assert changed == ("intent/claims/bad\ufffd.md",)


def test_a_commit_quotes_the_ascii_names_git_quotes_and_none_splits_it(repository):
    odd = ("\na.md", 'a"b.md', "a\\b.md", "a\nb.md", "a\x1eb.md", "a\x1fb.md")
    commit_files(repository, {name: "x" for name in odd}, "odd")
    commit_files(repository, {"z.md": "x"}, "next")

    found = git.commits(repository, "HEAD~2..HEAD")
    assert [(subject, changed) for _, subject, changed in found] == [
        ("odd", tuple(f'"{name}"' for name in sorted(odd))),
        ("next", ("z.md",)),
    ]


def test_a_signature_git_is_set_to_show_is_no_part_of_a_ranges_commits(repository):
    commit_files(repository, {"a.py": ""}, "first")
    commit_files(repository, {"b.py": ""}, "second")
    show_a_signature_on_head(repository, repository / ".git" / "checker")
    # Git does print the line when it is not told otherwise.
    assert "checked a signature" in run_git(repository, "log", "--format=%s")

    for span, expected in (
        ("HEAD~1..HEAD", [("second", ("b.py",))]),
        ("HEAD~2..HEAD", [("first", ("a.py",)), ("second", ("b.py",))]),
    ):
        found = git.commits(repository, span)
        assert [(subject, changed) for _, subject, changed in found] == expected


def test_an_empty_commit_between_two_others_has_no_names(repository):
    run_git(repository, "config", "user.name", "t")
    run_git(repository, "config", "user.email", "t@example.com")
    commit_files(repository, {"a.py": ""}, "first")
    assert git.commit_empty(repository, "empty") is True
    commit_files(repository, {"b.py": ""}, "last")

    found = git.commits(repository, "HEAD~3..HEAD")
    assert [(subject, changed) for _, subject, changed in found] == [
        ("first", ("a.py",)),
        ("empty", ()),
        ("last", ("b.py",)),
    ]


def test_a_merge_that_conflicts_is_left_and_its_files_are_listed(remote):
    git.switch_new(remote, "task/claims/01-endpoint", "origin/main")
    commit_files(remote, {"api/status.py": "status = 'here'\n"}, "here")
    run_git(remote, "switch", "-q", "main")
    commit_files(remote, {"api/status.py": "status = 'there'\n"}, "there")
    commit_files(remote, {"README.md": "claims\n"}, "no clash")
    run_git(remote, "switch", "-q", "task/claims/01-endpoint")
    assert (git.merging(remote), git.conflicts(remote)) == (False, ())

    assert git.merge(remote, "main~1").ok is False
    assert (git.merging(remote), git.conflicts(remote)) == (True, ("api/status.py",))

    (remote / "api" / "status.py").write_text("status = 'both'\n")
    run_git(remote, "add", "api/status.py")
    assert (git.merging(remote), git.conflicts(remote)) == (True, ())
    run_git(remote, "commit", "-q", "--no-edit")
    assert git.merging(remote) is False

    assert git.merge(remote, "main").ok is True
    assert (remote / "README.md").is_file()
    assert run_git(remote, "status", "--porcelain") == ""


def test_a_branch_is_put_at_the_remotes_commit_whether_it_is_made_or_moved(remote):
    task = "task/claims/01-endpoint"
    other = second_clone(remote)
    git.switch_new(other, task, "origin/main")
    commit_files(other, {"api/status.py": "status = 'ok'\n"}, "the endpoint")
    run_git(other, "push", "-q", "origin", task)
    git.fetch(remote)
    theirs = run_git(other, "rev-parse", "HEAD")

    # The clone has no such branch: it is made, with the remote's as its upstream.
    assert git.switch_from_remote(remote, task).ok
    assert git.current_branch(remote) == task
    assert run_git(remote, "rev-parse", "HEAD") == theirs
    assert run_git(remote, "status", "--porcelain") == ""
    upstream = run_git(remote, "rev-parse", "--abbrev-ref", f"{task}@{{upstream}}")
    assert upstream.strip() == f"origin/{task}"

    # One that is there, somewhere else, is moved: from another branch, and
    # from the branch itself.
    run_git(remote, "switch", "-q", "main")
    run_git(remote, "branch", "-q", "-f", task, "main")
    assert git.switch_from_remote(remote, task).ok
    assert run_git(remote, "rev-parse", "HEAD") == theirs
    run_git(remote, "reset", "-q", "--hard", "main")
    assert git.switch_from_remote(remote, task).ok
    assert (git.current_branch(remote), run_git(remote, "rev-parse", "HEAD")) == (
        task,
        theirs,
    )

    # The remote has no branch of that name: nothing is made, and nothing moves.
    assert not git.switch_from_remote(remote, "task/claims/02-panel").ok
    assert git.current_branch(remote) == task
    assert git.has_branch(remote, "refs/heads/task/claims/02-panel") is False


def test_a_branch_is_put_at_the_remotes_commit_where_no_upstream_can_be_recorded(
    remote,
):
    task = "task/claims/01-endpoint"
    other = second_clone(remote)
    git.switch_new(other, task, "origin/main")
    commit_files(other, {"api/status.py": "status = 'ok'\n"}, "the endpoint")
    run_git(other, "push", "-q", "origin", task)
    git.fetch(remote)
    # Git writes its configuration through this file, and cannot while it is
    # there. A sandboxed session cannot write the configuration either.
    lock = remote / ".git" / "config.lock"
    lock.write_text("")

    assert git.switch_from_remote(remote, task).ok

    lock.unlink()
    assert git.current_branch(remote) == task
    assert run_git(remote, "rev-parse", "HEAD") == run_git(other, "rev-parse", "HEAD")
    assert run_git(remote, "status", "--porcelain") == ""
    assert git.setting(remote, f"branch.{task}.remote") == ""


def test_a_branch_lacks_what_only_the_other_has_and_a_merge_commit_counts(remote):
    task = "task/claims/01-endpoint"
    git.switch_new(remote, task, "origin/main")
    assert git.lacks(remote, task, "origin/main") is False
    assert git.lacks(remote, "origin/main", task) is False

    commit_files(remote, {"api/status.py": "status = 'ok'\n"}, "the endpoint")
    assert git.lacks(remote, "origin/main", task) is True
    assert git.lacks(remote, task, "origin/main") is False

    # A ref that is not there has nothing, and nothing is lacking in it.
    assert git.lacks(remote, task, "origin/task/claims/none") is False
    assert git.lacks(remote, "refs/heads/none", "origin/main") is False

    # Two merges of the same two commits: each lacks only the other's merge
    # commit, which `commits` leaves out.
    run_git(remote, "switch", "-q", "main")
    commit_files(remote, {"README.md": "claims\n"}, "main moves on")
    run_git(remote, "branch", "-q", "theirs", task)
    run_git(remote, "switch", "-q", task)
    run_git(remote, "merge", "-q", "--no-ff", "-m", "merge here", "main")
    run_git(remote, "switch", "-q", "theirs")
    run_git(remote, "merge", "-q", "--no-ff", "-m", "merge there", "main")
    assert git.commits(remote, f"{task}..theirs") == ()
    assert git.lacks(remote, task, "theirs") is True


def test_a_push_says_what_git_printed_and_whether_it_was_taken(remote):
    run_git(remote, "switch", "-q", "-c", "task/x")
    run_git(remote, "commit", "-q", "--allow-empty", "-m", "x")

    pushed = git.push(remote, "task/x", git.head(remote), "")

    assert pushed.ok
    assert f"{git.head(remote)}:refs/heads/task/x" in pushed.out


def test_where_a_bare_push_goes_is_the_upstream_git_would_push_to(remote):
    assert git.push_destination(remote) == "main"
    run_git(remote, "switch", "-q", "-c", "task/x", "--no-track")
    assert git.push_destination(remote) == ""
    run_git(remote, "config", "push.default", "upstream")
    run_git(remote, "branch", "-q", "--set-upstream-to=origin/main")
    assert git.push_destination(remote) == "main"


def test_history_gives_each_commit_with_its_time_and_files_oldest_first(repository):
    commit_files(repository, {"a b.md": "x"}, "add it")

    first, last = git.history(repository, "main")

    assert (first[2], first[3]) == ("intent", ("intent/claims/intent.md",))
    assert last[3] == ("a b.md",)
    assert 0 < first[1] <= last[1]


def test_history_leaves_out_the_files_a_commit_removed(repository):
    commit_files(repository, {"a.md": "x"}, "add it")
    run_git(repository, "rm", "-q", "a.md")
    run_git(repository, "commit", "-q", "-m", "remove it")

    *_, last = git.history(repository, "main")

    assert (last[2], last[3]) == ("remove it", ())


def test_a_merge_says_where_its_branch_left_main_and_what_it_brought(repository):
    left = git.commit_at(repository, "main")
    run_git(repository, "switch", "-q", "-c", "side")
    commit_files(repository, {"a.py": "x"}, "a")
    run_git(repository, "switch", "-q", "main")
    commit_files(repository, {"other.py": "y"}, "other")
    run_git(repository, "switch", "-q", "side")
    run_git(repository, "merge", "-q", "--no-edit", "main")
    run_git(repository, "switch", "-q", "main")
    run_git(repository, "merge", "-q", "--no-ff", "--no-edit", "side")
    merge = git.commit_at(repository, "main")

    assert git.left_at(repository, merge) == left
    assert git.changes_between(repository, f"{merge}^1", merge) == (("A", "a.py"),)


def test_changes_give_each_name_exactly(repository):
    names = ("app/[id]/page.tsx", 'say "hi".txt', "back\\slash.txt", "a\ttab.txt")
    before = git.commit_at(repository, "HEAD")
    commit_files(repository, dict.fromkeys(names, "x"), "odd names")

    changes = git.changes_between(repository, before, "HEAD")

    assert sorted(changes) == sorted(("A", name) for name in names)


def test_changes_leave_out_a_path_that_is_not_utf_8(repository):
    before = git.commit_at(repository, "HEAD")
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    # macOS makes no such file on disk, so the commit is built in the index. The
    # surrogate reaches git as the byte 0xff.
    for name in ("bad\udcff.txt", "plain.txt"):
        entry = f"100644,{blob},{name}"
        run_git(repository, "update-index", "--add", "--cacheinfo", entry)
    run_git(repository, "commit", "-q", "-m", "a name that is not UTF-8")

    assert git.changes_between(repository, before, "HEAD") == (("A", "plain.txt"),)


def test_changes_from_a_commit_that_is_not_there_are_none(repository):
    assert git.changes_between(repository, "no-such-commit", "HEAD") == ()


def commit_on(repository, branch, name):
    """Commit one new file on a branch and give the commit."""
    run_git(repository, "switch", "-q", branch)
    commit_files(repository, {name: name}, name)
    return git.commit_at(repository, "HEAD")


def merge_into(repository, branch, ref):
    """Merge a ref into a branch with a merge commit, and give that commit."""
    run_git(repository, "switch", "-q", branch)
    run_git(repository, "merge", "-q", "--no-ff", "--no-edit", ref)
    return git.commit_at(repository, "HEAD")


def test_a_branch_that_had_main_merged_into_it(repository):
    left = git.commit_at(repository, "main")
    run_git(repository, "branch", "side")
    work = commit_on(repository, "side", "a.py")
    taken = commit_on(repository, "main", "other.py")
    merge_into(repository, "side", "main")
    later = commit_on(repository, "main", "later.py")
    merge = merge_into(repository, "main", "side")

    assert git.merge_bases(repository, merge) == (taken,)
    assert set(git.merged_parents(repository, merge)) == {work, taken}
    assert git.first_parents_since(repository, merge, left) == (later, taken)


def test_a_branch_that_merged_only_the_branch_it_was_stacked_on(repository):
    left = git.commit_at(repository, "main")
    run_git(repository, "branch", "below")
    commit_on(repository, "below", "base.py")
    run_git(repository, "branch", "side", "below")
    work = commit_on(repository, "side", "a.py")
    below = commit_on(repository, "below", "more.py")
    merge_into(repository, "side", "below")
    moved = commit_on(repository, "main", "other.py")
    merge = merge_into(repository, "main", "side")

    assert git.merge_bases(repository, merge) == (left,)
    assert set(git.merged_parents(repository, merge)) == {work, below}
    assert git.first_parents_since(repository, merge, left) == (moved,)


def test_a_merge_whose_parents_have_two_best_common_commits(repository):
    left = git.commit_at(repository, "main")
    run_git(repository, "branch", "side")
    work = commit_on(repository, "side", "a.py")
    other = commit_on(repository, "main", "other.py")
    merge_into(repository, "side", other)
    crossed = merge_into(repository, "main", work)
    merge = merge_into(repository, "main", "side")

    assert sorted(git.merge_bases(repository, merge)) == sorted((work, other))
    assert set(git.merged_parents(repository, merge)) == {work, other}
    assert git.first_parents_since(repository, merge, left) == (crossed, other)


@pytest.mark.parametrize(
    ("below", "has_top", "in_git_folder"),
    [(".", True, False), ("intent/claims", True, False), (".git", False, True)],
)
def test_the_top_and_gits_own_folder(repository, below, has_top, in_git_folder):
    folder = repository / below
    assert git.top(folder) == (repository if has_top else None)
    assert git.inside_git_folder(folder) is in_git_folder


def test_an_inherited_git_dir_does_not_move_the_top(repository, monkeypatch):
    monkeypatch.setenv("GIT_DIR", str(repository / ".git"))
    monkeypatch.delenv("GIT_WORK_TREE", raising=False)
    assert git.top(repository / "intent") == repository
    assert git.inside_git_folder(repository / ".git") is True


def test_a_range_is_said_to_hold_a_merge_commit_only_when_it_has_one(remote):
    run_git(remote, "switch", "-q", "-c", "task/claims/01-a")
    commit_files(remote, {"app.py": "x = 1\n"}, "code")
    span = "origin/main..task/claims/01-a"
    assert git.holds_merge(remote, span) is False

    move_main(remote)
    assert git.fetch(remote) is True
    run_git(remote, "merge", "-q", "--no-ff", "-m", "merge main", "origin/main")

    assert git.holds_merge(remote, span) is True
    assert git.holds_merge(remote, "origin/main..task/claims/09-gone") is False


CLAIMS = "task/claims/01-endpoint"


@pytest.fixture
def narrow(remote):
    """A `--single-branch` clone of the `remote` fixture's origin."""
    origin = remote.parent / "origin.git"
    folder = remote.parent / "narrow"
    run_git(remote.parent, "clone", "-q", "--single-branch", str(origin), str(folder))
    return folder


def test_one_branch_is_brought_into_a_single_branch_clone(remote, narrow):
    before = git.fetch_refspecs(narrow)
    run_git(second_clone(remote), "push", "-q", "origin", f"main:{CLAIMS}")

    assert git.fetch(narrow) is True
    assert git.remote_branches(narrow) == {"main"}
    assert git.fetch_branch(narrow, CLAIMS, 20) is True
    assert git.remote_branches(narrow) == {"main", CLAIMS}
    assert git.commit_at(narrow, f"origin/{CLAIMS}") == git.commit_at(narrow, "main")
    assert before == ("+refs/heads/main:refs/remotes/origin/main",)
    assert git.fetch_refspecs(narrow) == before


def test_a_branch_deleted_on_the_remote_leaves_no_ref(remote, narrow):
    other = second_clone(remote)
    run_git(other, "push", "-q", "origin", f"main:{CLAIMS}")
    assert git.fetch_branch(narrow, CLAIMS, 20) is True
    run_git(other, "push", "-q", "origin", f":{CLAIMS}")

    assert git.fetch_branch(narrow, CLAIMS, 20) is True
    assert git.remote_branches(narrow) == {"main"}
    assert git.drop_remote_ref(narrow, CLAIMS) is True


def test_a_remote_that_cannot_be_reached_keeps_the_ref(remote, narrow):
    run_git(second_clone(remote), "push", "-q", "origin", f"main:{CLAIMS}")
    assert git.fetch_branch(narrow, CLAIMS, 20) is True
    run_git(narrow, "remote", "set-url", "origin", str(remote.parent / "gone.git"))

    assert git.remote_heads(narrow, (CLAIMS,), 20) is None
    assert git.fetch_branch(narrow, CLAIMS, 20) is False
    assert git.remote_branches(narrow) == {"main", CLAIMS}


def test_a_longer_ref_that_ends_in_the_name_is_not_the_branch(remote, narrow):
    run_git(second_clone(remote), "push", "-q", "origin", f"main:x/{CLAIMS}")

    assert git.remote_heads(narrow, (CLAIMS,), 20) == frozenset()
    assert git.remote_heads(narrow, (CLAIMS, "main"), 20) == {"main"}


def test_asking_about_no_branches_does_not_ask_the_remote(remote):
    run_git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    assert git.remote_heads(remote, (), 20) == frozenset()


def test_asking_the_remote_gives_up_at_its_limit(remote, monkeypatch):
    run_git(remote, "remote", "set-url", "origin", "ssh://nowhere.invalid/claims.git")
    monkeypatch.setenv("GIT_SSH_COMMAND", "sleep 5 #")
    started = time.monotonic()
    assert git.remote_heads(remote, ("main",), 0.5) is None
    assert time.monotonic() - started < 4


SPEC = "intent/claims/spec.md"
HELD = frozenset({"intent/claims/intent.md"})


def test_the_paths_held_include_a_document_deleted_since(repository):
    commit_files(repository, {SPEC: "s\n", ".asdlc/checks": "x\n", "a.py": ""}, "add")
    run_git(repository, "rm", "-q", "-r", "intent", ".asdlc")
    run_git(repository, "commit", "-q", "-m", "delete")
    assert git.documents_on(repository, "main") == frozenset()
    assert git.paths_held(repository) == HELD | {SPEC, ".asdlc/checks"}


@pytest.mark.parametrize("kind", ["branch", "tag"])
def test_the_paths_held_include_one_only_a_branch_or_a_tag_reaches(repository, kind):
    run_git(repository, "switch", "-q", "-c", "other")
    commit_files(repository, {SPEC: "s\n"}, "spec")
    if kind == "tag":
        run_git(repository, "tag", "kept")
    run_git(repository, "switch", "-q", "main")
    if kind == "tag":
        run_git(repository, "branch", "-q", "-D", "other")
    assert git.paths_held(repository) == HELD | {SPEC}


def test_the_paths_held_include_a_file_that_only_a_merge_commit_adds(repository):
    run_git(repository, "switch", "-q", "-c", "other")
    commit_files(repository, {"a.py": ""}, "code")
    run_git(repository, "switch", "-q", "main")
    run_git(repository, "merge", "-q", "--no-ff", "--no-commit", "other")
    commit_files(repository, {SPEC: "s\n"}, "merge")
    assert git.paths_held(repository) == HELD | {SPEC}


def test_the_paths_held_are_read_when_head_is_unborn(repository):
    run_git(repository, "switch", "-q", "--orphan", "empty")
    assert git.paths_held(repository) == HELD


def test_a_history_git_cannot_read_gives_no_paths_held(tmp_path):
    assert git.paths_held(tmp_path) is None


def both_readers(repository):
    """Give what each reader of names lists under `intent/` for the branch `docs`."""
    listed, said = git.changed_since(repository, "main", "docs")
    assert said is None
    changed = frozenset(listed)
    return changed, git.documents_on(repository, "docs") - git.documents_on(
        repository, "main"
    )


def test_names_that_are_not_ascii_or_hold_a_space_are_given_as_they_are(repository):
    names = {f"intent/claims/{name}" for name in ("noté.md", "a note.md", 'noté"x.md')}
    run_git(repository, "switch", "-q", "-c", "docs")
    commit_files(repository, {name: "x" for name in names}, "documents")

    assert both_readers(repository) == (names, names)


def test_a_name_that_is_not_utf_8_keeps_its_folder(repository):
    run_git(repository, "switch", "-q", "-c", "docs")
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    # The surrogate reaches git as the byte 0xff, which macOS makes no file for.
    entry = f"100644,{blob},intent/claims/bad\udcff.md"
    run_git(repository, "update-index", "--add", "--cacheinfo", entry)
    run_git(repository, "commit", "-q", "-m", "a name that is not UTF-8")

    names = {"intent/claims/bad\ufffd.md"}
    assert both_readers(repository) == (names, names)


def test_ascii_names_that_git_quotes_stay_quoted(repository):
    odd = ('a"b.md', "a\\b.md", "a\nb.md", "a\x7fb.md")
    run_git(repository, "switch", "-q", "-c", "docs")
    commit_files(repository, {f"intent/claims/{name}": "x" for name in odd}, "odd")

    names = {f'"intent/claims/{name}"' for name in odd}
    assert both_readers(repository) == (names, names)


# The surrogate reaches git as the byte 0xff, which macOS makes no file for.
BAD = "intent/claims/bad\udcff.md"
REPLACED = "intent/claims/bad\ufffd.md"


def stage_bad_name(root, text):
    """Put a document whose name is not UTF-8 in the index, with no file."""
    (root / "text").write_text(text)
    blob = run_git(root, "hash-object", "-w", "text").strip()
    (root / "text").unlink()
    run_git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},{BAD}")
    return blob


def test_a_document_whose_name_is_not_utf_8_is_read_with_its_text(repository):
    stage_bad_name(repository, "a note\n")
    run_git(repository, "commit", "-q", "-m", "a name that is not UTF-8")

    read, unreadable = git.document_texts_at(repository, "HEAD")
    assert (dict(read)[REPLACED], unreadable) == ("a note\n", ())


def test_a_staged_name_that_is_not_utf_8_is_not_committed(repository):
    stage_bad_name(repository, "a note\n")

    assert git.uncommitted(repository) == ((REPLACED,), None)


def test_a_name_in_conflict_that_is_not_utf_8_is_listed(repository):
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    entries = "".join(f"100644 {blob} {stage}\t{BAD}\n" for stage in (1, 2, 3))
    subprocess.run(
        ["git", "-C", str(repository), "update-index", "--index-info"],
        input=entries.encode(errors="surrogateescape"),
        check=True,
    )
    # Git prints the name's own bytes only when it is told not to quote them.
    run_git(repository, "config", "core.quotePath", "false")

    assert git.conflicts(repository) == (REPLACED,)


def test_a_merge_that_prints_a_name_that_is_not_utf_8_gives_false(repository):
    run_git(repository, "switch", "-q", "-c", "other")
    stage_bad_name(repository, "theirs\n")
    run_git(repository, "commit", "-q", "-m", "theirs")
    run_git(repository, "switch", "-q", "main")
    stage_bad_name(repository, "ours\n")
    run_git(repository, "commit", "-q", "-m", "ours")

    assert git.merge(repository, "other").ok is False


def test_local_branches_and_tags_are_named_in_full_when_they_share_a_name(repository):
    run_git(repository, "branch", "spec/x")
    run_git(repository, "tag", "spec/x")
    run_git(repository, "tag", "v1")

    assert git.local_branches(repository) == {"main", "spec/x"}
    assert git.local_tags(repository) == {"spec/x", "v1"}


def test_a_full_ref_is_diffed_as_the_branch_when_a_tag_shares_its_name(repository):
    run_git(repository, "switch", "-q", "-c", "spec/x")
    commit_files(repository, {"app.py": "1\n"}, "code")
    run_git(repository, "tag", "spec/x", "main")

    changed = git.changed_since(repository, "main", "refs/heads/spec/x")
    assert changed == (("app.py",), None)


def test_each_remotes_branches_are_those_last_fetched(repository):
    run_git(repository, "remote", "add", "origin", "nowhere")
    run_git(repository, "remote", "add", "fork", "elsewhere")
    run_git(repository, "update-ref", "refs/remotes/origin/main", "main")
    run_git(repository, "update-ref", "refs/remotes/fork/spec/a", "main")
    run_git(
        repository, "symbolic-ref", "refs/remotes/fork/HEAD", "refs/remotes/fork/spec/a"
    )

    assert git.remotes(repository) == ("fork", "origin")
    assert git.remote_branches(repository) == {"main"}
    assert git.remote_branches(repository, "fork") == {"spec/a"}


def test_every_value_of_a_setting_is_read_in_order(repository):
    assert git.settings(repository, "remote.origin.push") == ()
    run_git(repository, "config", "--add", "remote.origin.push", "a:b")
    run_git(repository, "config", "--add", "remote.origin.push", "+c")

    assert git.settings(repository, "remote.origin.push") == ("a:b", "+c")


def test_the_upstream_ref_of_each_branch_that_has_one(repository):
    assert git.upstreams(repository) == {}
    run_git(repository, "config", "branch.spec/a.b.merge", "refs/heads/up")
    run_git(repository, "config", "branch.Work.merge", "refs/heads/Other")
    run_git(repository, "config", "branch.Work.remote", "origin")

    assert git.upstreams(repository) == {
        "spec/a.b": "refs/heads/up",
        "Work": "refs/heads/Other",
    }


def test_a_switch_that_leaves_a_name_out_is_ok_and_says_so_with_the_bytes_replaced(
    remote, unwritable
):
    unwritable()
    run_git(remote, "fetch", "-q", "origin")
    main = run_git(remote, "rev-parse", "origin/main").strip()

    moved = git.switch_new(remote, "task/claims/01-endpoint", "origin/main")

    assert (moved.ok, moved.out) == (True, "")
    assert "unable to create file api/caf\ufffd.py" in moved.err
    # Going back to a commit that holds the name reads the same message.
    assert git.switch_back(remote, "main") is True
    assert git.switch_back(remote, main) is True
    assert git.position(remote) == main


def test_a_merge_that_cannot_create_a_file_is_not_ok_and_leaves_no_merge(
    remote, unwritable
):
    unwritable()
    run_git(remote, "fetch", "-q", "origin")
    commit_files(remote, {"mine.py": "mine = 1\n"}, "mine")

    merged = git.merge(remote, "origin/main")

    assert (merged.ok, merged.out, git.merging(remote)) == (False, "", False)
    assert "unable to create file api/caf\ufffd.py" in merged.err


@pytest.mark.parametrize(
    "switch",
    [
        lambda root: git.switch(root, "there"),
        lambda root: git.switch_new(root, "made", "main"),
        lambda root: git.switch_at(root, "there", "main"),
        lambda root: git.switch_from_remote(root, "main"),
    ],
    ids=["switch", "new", "at", "from remote"],
)
def test_a_switch_has_git_speak_its_own_words(remote, monkeypatch, switch):
    run_git(remote, "branch", "there")
    hook = remote / ".git" / "hooks" / "post-checkout"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\necho "locale=$LC_ALL" >&2\n')
    hook.chmod(0o755)
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")

    moved = switch(remote)

    assert moved.ok
    assert "locale=C\n" in moved.err


def test_history_and_messages_replace_the_bytes_that_are_not_utf_8(repository):
    (repository / "note.txt").write_text("x\n")
    run_git(repository, "add", "note.txt")
    run_git(repository, "commit", "-q", "-m", "cafe")
    # `git commit` turns such a byte into UTF-8, so the object is written as it is,
    # as another program's commit may be.
    made = subprocess.run(
        ["git", "-C", str(repository), "cat-file", "commit", "HEAD"],
        capture_output=True,
        check=True,
    ).stdout.replace(b"cafe", b"caf\xe9")
    written = subprocess.run(
        ["git", "-C", str(repository), "hash-object", "-t", "commit", "-w", "--stdin"],
        input=made,
        capture_output=True,
        check=True,
    ).stdout.decode()
    run_git(repository, "update-ref", "HEAD", written.strip())

    *_, (_, _, subject, changed) = git.history(repository, "HEAD")

    assert (subject, changed) == ("caf\ufffd", ("note.txt",))
    assert git.messages(repository, "HEAD~1..HEAD", "note.txt") == ("caf\ufffd",)


def test_the_files_of_a_merge_replace_the_bytes_that_are_not_utf_8(repository):
    base = run_git(repository, "rev-parse", "HEAD").strip()
    blob = run_git(repository, "rev-parse", "HEAD:intent/claims/intent.md").strip()
    entry = f"100644,{blob},api/bad\udcff.py"
    run_git(repository, "update-index", "--add", "--cacheinfo", entry)
    tree = run_git(repository, "write-tree").strip()
    side = run_git(repository, "commit-tree", "-p", base, "-m", "side", tree).strip()
    parents = ("-p", base, "-p", side)
    made = run_git(repository, "commit-tree", *parents, "-m", "merge", tree).strip()

    assert git.merged_files(repository, made) == {made: ("api/bad\ufffd.py",)}


def push_claim(clone):
    assert git.push_claim(clone, "task/x").ok


def push_one(clone):
    assert git.push(clone, "task/x", git.head(clone), "").ok


def delete_remote(clone):
    run_git(clone, "push", "-q", "--no-verify", "origin", "task/x")
    assert git.delete_remote(clone, "task/x", git.head(clone))


@pytest.mark.parametrize("push", [push_claim, push_one, delete_remote])
def test_a_push_has_no_terminal_to_ask_on(remote, push):
    run_git(remote, "switch", "-q", "-c", "task/x", "--no-track")
    run_git(remote, "commit", "-q", "--allow-empty", "-m", "x")
    hook = remote / ".git" / "hooks" / "pre-push"
    files.write_program(hook, "#!/bin/sh\nps -o pgid= -p $$ > .git/group\n")

    push(remote)

    # A program in a session of its own has no controlling terminal.
    assert int((remote / ".git" / "group").read_text()) != os.getpgrp()


def test_a_terminated_push_leaves_nothing_of_it_running(remote):
    hook = remote / ".git" / "hooks" / "pre-push"
    # The hook terminates this process while the push waits for it. The push is
    # in a session of its own, so the signal does not reach it by itself.
    lines = f"echo $$ > .git/pid\nkill -TERM {os.getpid()}\nexec sleep 30\n"
    files.write_program(hook, f"#!/bin/sh\n{lines}")
    run_git(remote, "commit", "-q", "--allow-empty", "-m", "x")
    before = signal.getsignal(signal.SIGTERM)

    with pytest.raises(KeyboardInterrupt):
        git.push(remote, "task/x", git.head(remote), "")

    assert signal.getsignal(signal.SIGTERM) == before

    pid = int((remote / ".git" / "pid").read_text())
    until = time.monotonic() + 5
    with pytest.raises(ProcessLookupError):
        while time.monotonic() < until:
            os.kill(pid, 0)
            time.sleep(0.05)


def test_the_paths_on_a_ref_are_those_of_the_whole_repository(repository):
    commit_files(repository, {"caf\xe9 a.md": "", "api/a.py": ""}, "more")
    (repository / "mine.py").write_text("")

    assert git.paths_on(repository / "api", "main") == {
        "caf\xe9 a.md",
        "api/a.py",
        "intent/claims/intent.md",
    }
    assert git.paths_on(repository, "gone") == frozenset()


def test_a_pull_requests_commit_is_brought_in_and_no_ref_is_written(remote):
    other = second_clone(remote)
    commit_files(other, {"a.txt": "a\n"}, "proposed")
    run_git(other, "push", "-q", "origin", "HEAD:refs/pull/7/head")
    commit = run_git(other, "rev-parse", "HEAD").strip()
    refs = run_git(remote, "for-each-ref")

    assert not git.fetch_pull(remote, 8, commit, 20)
    assert git.fetch_pull(remote, 7, commit, 20)
    assert not git.fetch_pull(remote, 7, "c" * 40, 20)
    assert run_git(remote, "for-each-ref") == refs
    assert not (remote / ".git" / "FETCH_HEAD").exists()


def test_what_a_commit_changed_in_a_file_is_since_it_left_main(repository):
    commit_files(repository, {"d/a[1].md": "a\nb\n"}, "a file")
    run_git(repository, "switch", "-q", "-c", "later")
    commit_files(repository, {"d/a[1].md": "a\nc", "new.md": "n\n"}, "revised")
    run_git(repository, "switch", "-q", "main")
    commit_files(repository, {"d/a[1].md": "main moved on\n"}, "after")

    def change(path: str) -> str:
        return git.file_change(repository, "main", "later", path)

    hunk = "@@ -1,2 +1,2 @@\n a\n-b\n+c\n\\ No newline at end of file\n"
    assert change("d/a[1].md") == hunk
    assert change("new.md") == ""
    assert change("intent/claims/intent.md") == ""


def test_the_skills_at_a_commit_are_those_with_a_skill_file(repository):
    skills = {
        f"{folder}.claude/skills/{path}": "s\n"
        for folder in ("", "app/")
        for path in (f"a{folder[:1]}/SKILL.md", "b/notes.md", "c/deep/SKILL.md")
    }
    commit_files(repository, skills, "skills")

    assert git.skills_on(repository, "main") == {"a"}
    assert git.skills_on(repository, "main", "app/") == {"aa"}
