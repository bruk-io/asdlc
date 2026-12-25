"""The files `io` reads: what is on disk, handed back as plain values."""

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
