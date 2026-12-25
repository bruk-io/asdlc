"""The files `io` reads: what is on disk, handed back as plain values."""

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
