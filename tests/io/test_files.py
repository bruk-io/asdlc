"""The files `io` reads: what is on disk, handed back as plain values."""

import os

import pytest

from asdlc.io import files


def test_the_repositorys_skills_are_the_folders_that_hold_a_skill_file(tmp_path):
    skills = tmp_path / ".claude" / "skills"
    for name in ("pii-in-logs", "api-shape"):
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md").write_text("")
    (skills / "empty").mkdir()
    (skills / "SKILL.md").write_text("")
    assert files.skill_names(tmp_path) == ("api-shape", "pii-in-logs")


def test_a_repository_with_no_skills_folder_has_none(tmp_path):
    assert files.skill_names(tmp_path) == ()


def test_only_a_folder_that_exists_is_a_folder(tmp_path):
    (tmp_path / "file").write_text("")
    assert files.is_folder(tmp_path)
    assert not files.is_folder(tmp_path / "file")
    assert not files.is_folder(tmp_path / "no-such-folder")


def not_utf8(entry):
    entry.write_bytes(b"\xff\xfe")


def dangling(entry):
    entry.symlink_to("no-such-file")


def folder(entry):
    entry.mkdir()


def no_permission(entry):
    entry.write_text("")
    entry.chmod(0)
    if os.access(entry, os.R_OK):
        pytest.skip("this user may read a file with no read permission")


@pytest.mark.parametrize(
    ("make", "reason"),
    [
        (not_utf8, "not-utf-8"),
        (dangling, "dangling-symlink"),
        (folder, "directory"),
        (no_permission, "permission"),
    ],
)
def test_an_entry_that_cannot_be_read_is_handed_back_with_why(tmp_path, make, reason):
    intent = tmp_path / "intent" / "claims"
    intent.mkdir(parents=True)
    (intent / "intent.md").write_text("caf\u00e9\n", encoding="utf-8")
    make(intent / "spec.md")

    assert files.document_texts(tmp_path) == (
        (("intent/claims/intent.md", "caf\u00e9\n"),),
        (("intent/claims/spec.md", reason),),
    )


@pytest.mark.parametrize(
    ("content", "read"),
    [
        (b"a\r\nb\n", ("a\nb\n", False)),
        (None, (None, False)),
        (b"a\xff\n", (None, True)),
    ],
    ids=["UTF-8", "no file", "not UTF-8"],
)
def test_read_utf8_tells_a_file_that_is_not_utf8_from_no_file(tmp_path, content, read):
    path = tmp_path / "policies.md"
    if content is not None:
        path.write_bytes(content)
    assert files.read_utf8(path) == read


@pytest.mark.parametrize(
    ("content", "read"),
    [
        (b"a\r\nb\n", ("a\r\nb\n", False)),
        (None, (None, False)),
        (b"a\xff\n", (None, True)),
    ],
    ids=["UTF-8", "no file", "not UTF-8"],
)
def test_read_exact_keeps_line_endings_and_tells_a_file_not_utf8(
    tmp_path, content, read
):
    path = tmp_path / "spec.md"
    if content is not None:
        path.write_bytes(content)
    assert files.read_exact(path) == read


@pytest.mark.parametrize(
    "content, mode", [(b"text", 0o644), (b"\xff\xfe", 0o644), (b"text", 0o000)]
)
def test_a_file_is_there_whether_or_not_it_can_be_read(tmp_path, content, mode):
    path = tmp_path / "task.md"
    path.write_bytes(content)
    path.chmod(mode)

    assert files.has_file(path)


def test_no_file_is_there_for_nothing_a_folder_or_a_dangling_link(tmp_path):
    (tmp_path / "folder.md").mkdir()
    (tmp_path / "link.md").symlink_to("no-such-file")

    for name in ("nothing.md", "folder.md", "link.md"):
        assert not files.has_file(tmp_path / name)
