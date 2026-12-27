"""Running a check line through the shell."""

from asdlc.io import checks


def test_a_line_gives_its_status_and_both_streams_in_order(tmp_path):
    line = "echo one; echo two >&2; echo three; exit 3"

    assert checks.run(line, tmp_path) == (3, "one\ntwo\nthree\n")


def test_a_line_runs_in_the_folder_given_and_finds_stdin_empty(tmp_path):
    (tmp_path / "here").write_text("found\n")

    assert checks.run("cat - here", tmp_path) == (0, "found\n")


def test_output_that_is_not_utf8_is_still_read(tmp_path):
    assert checks.run("printf '\\377'", tmp_path) == (0, "\ufffd")


def test_pwd_is_the_folder_given_however_it_was_reached(tmp_path, monkeypatch):
    real = tmp_path.resolve() / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real)
    monkeypatch.chdir(tmp_path / "link")
    monkeypatch.setenv("PWD", str(tmp_path / "link"))

    assert checks.run('echo "$PWD"', real) == (0, f"{real}\n")
