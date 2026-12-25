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
