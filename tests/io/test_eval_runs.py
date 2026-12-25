"""The copy an eval runs in, and how a program is run in it."""

import os
import time

import pytest

from asdlc.io import evals, git
from tests.conftest import commit_files
from tests.conftest import git as run_git

ENV = {"PATH": os.environ["PATH"]}


@pytest.fixture
def copy():
    folder = evals.new_folder()
    yield folder
    evals.remove_folder(folder)


def test_a_copy_holds_the_start_and_todays_configuration_and_nothing_later(
    repository, copy
):
    commit_files(
        repository,
        {"CLAUDE.md": "old", ".asdlc/evals/a.toml": "x", ".claude/old.md": "o"},
        "start",
    )
    start = git.commit_at(repository, "main")
    commit_files(repository, {"CLAUDE.md": "new", "answer.py": "x"}, "answer")
    run_git(repository, "rm", "-q", ".claude/old.md")
    (repository / ".claude").mkdir(exist_ok=True)
    (repository / ".claude" / "settings.local.json").write_text("mine")

    assert evals.make_copy(repository, start, copy)

    assert (copy / "CLAUDE.md").read_text() == "new"
    assert not (copy / "answer.py").exists()
    assert not (copy / ".asdlc" / "evals").exists()
    assert not (copy / ".claude").exists()
    assert not (copy / ".git" / "FETCH_HEAD").exists()
    assert run_git(copy, "remote").strip() == ""
    assert run_git(copy, "rev-parse", "HEAD~1").strip() == start
    assert run_git(copy, "status", "--porcelain").strip() == ""


def _persons(repository):
    """Give the branches, index, work tree and object files of a repository."""
    objects = repository / ".git" / "objects"
    return (
        run_git(repository, "for-each-ref"),
        run_git(repository, "ls-files", "-s"),
        evals.manifest(repository),
        sorted(path for path in objects.rglob("*") if path.is_file()),
    )


def _made(folder):
    """Give what a copy holds: its tree, the commit before it, files and remotes."""
    return (
        run_git(folder, "rev-parse", "HEAD^{tree}"),
        run_git(folder, "rev-parse", "HEAD~1"),
        evals.manifest(folder),
        run_git(folder, "remote"),
    )


@pytest.mark.parametrize("staged", [False, True], ids=["clean", "staged"])
@pytest.mark.parametrize(
    ("variable", "named"),
    [
        ("GIT_DIR", ".git"),
        ("GIT_WORK_TREE", "."),
        ("GIT_INDEX_FILE", ".git/index"),
        ("GIT_OBJECT_DIRECTORY", ".git/objects"),
        ("GIT_COMMON_DIR", ".git"),
    ],
)
def test_an_inherited_repository_variable_does_not_reach_a_copy(
    repository, copy, monkeypatch, variable, named, staged
):
    commit_files(repository, {"CLAUDE.md": "rules", "answer.py": "x"}, "start")
    if staged:
        (repository / "answer.py").write_text("y")
        run_git(repository, "add", "answer.py")
    start = git.commit_at(repository, "main")
    other = evals.new_folder()
    try:
        assert evals.make_copy(repository, start, other)
        before = _persons(repository)

        with monkeypatch.context() as patch:
            patch.setenv(variable, str(repository / named))
            made = evals.make_copy(repository, start, copy)

        assert _persons(repository) == before
        assert made
        assert (copy / ".git").is_dir()
        assert _made(copy) == _made(other)
        assert run_git(copy, "remote") == ""
        assert run_git(copy, "rev-parse", "HEAD~1").strip() == start
        head = run_git(copy, "rev-parse", "HEAD")
        assert run_git(copy, "rev-list", "--all", f"^{start}") == head
    finally:
        evals.remove_folder(other)


def test_a_write_that_a_link_would_send_outside_the_copy_is_refused(copy, tmp_path):
    (copy / "tests").symlink_to(tmp_path)

    assert not evals.write_files(copy, {"a": b"x", "tests/t.py": b"x"})

    assert not (tmp_path / "t.py").exists()
    assert not (copy / "a").exists()


def test_a_manifest_sees_links_and_leaves_git_out(copy):
    (copy / ".git").mkdir()
    (copy / ".git" / "config").write_text("x")
    (copy / "a").write_text("x")
    (copy / "out").symlink_to("/")

    assert sorted(evals.manifest(copy)) == ["a", "out"]


def test_what_a_program_leaves_running_is_killed_with_it(copy):
    status, lines, why = evals.run(
        ["sh", "-c", "(sleep 1; echo late > late) & echo hi"], copy, ENV, 30
    )
    time.sleep(1.5)

    assert (status, lines, why) == (0, ("hi",), "")
    assert not (copy / "late").exists()


@pytest.mark.parametrize(
    ("limit", "refused", "why"),
    [
        (0.3, lambda line: None, "more than 0.3 seconds"),
        (30, lambda line: "no" if line == "go" else None, "no"),
    ],
)
def test_a_program_is_stopped_at_its_limit_or_on_a_line_refused(
    copy, limit, refused, why
):
    began = time.monotonic()
    _, _, said = evals.run(["sh", "-c", "echo go; sleep 20"], copy, ENV, limit, refused)

    assert why in said
    assert time.monotonic() - began < 10


def test_no_line_is_lost_while_a_program_writes_as_it_is_read(copy, monkeypatch):
    monkeypatch.setattr(evals, "_WAIT", 0.001)
    script = "i=0; while [ $i -lt 60000 ]; do echo $i; i=$((i+1)); done"

    _, lines, _ = evals.run(["sh", "-c", script], copy, ENV, 60)

    assert lines == tuple(map(str, range(60000)))
