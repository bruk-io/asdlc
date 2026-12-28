"""`asdlc rebuild`, on the worked example and on programs of a line.

The example's original is COBOL. It is judged by its recordings, except in the one
test that compiles it.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from asdlc.cli import cli
from asdlc.domain import rebuild
from tests.conftest import ROOT

EXAMPLE = ROOT / "examples" / "postage"


def run(root: Path, *args: str) -> Result:
    return CliRunner().invoke(cli, ["rebuild", *args, "--root", str(root)])


@pytest.fixture
def example(tmp_path) -> Path:
    """A copy of the example, for a test to change."""
    copy = tmp_path / "postage"
    shutil.copytree(EXAMPLE, copy, ignore=shutil.ignore_patterns("bin"))
    return copy


@pytest.fixture
def small(tmp_path):
    """Make a rebuild of two one-line programs, with one case named `one`."""

    def make(old: str, new: str, case: str = "", extra: str = "") -> Path:
        cases = tmp_path / "small" / rebuild.CASES
        cases.mkdir(parents=True)
        (cases / "one.toml").write_text(f'proves = ["a.R1"]\n{case}')
        (tmp_path / "small" / rebuild.SETTINGS).write_text(
            f"seconds = 2\n[old]\ncommand = {json.dumps(old)}\n{extra}"
            f"[new]\ncommand = {json.dumps(new)}\n{extra}"
        )
        return tmp_path / "small"

    return make


def test_the_examples_documents_and_cases_are_clean():
    linted = CliRunner().invoke(cli, ["document", "check", "--root", str(EXAMPLE)])
    assert (linted.exit_code, linted.stdout) == (0, "")
    checked = run(EXAMPLE, "check")
    assert (checked.exit_code, checked.stdout) == (0, "")


def test_the_examples_rebuild_does_what_the_recordings_say():
    done = run(EXAMPLE, "start", "--from-record")
    assert done.exit_code == 0, done.output
    names = [path.stem for path in sorted((EXAMPLE / rebuild.CASES).glob("*.toml"))]
    assert done.stdout.splitlines() == [f"{name}\tsame\t" for name in names]
    assert done.stderr == f"passed {len(names)} of {len(names)}\n"


@pytest.mark.skipif(
    shutil.which("cobc") is None or shutil.which("make") is None,
    reason="there is no GnuCOBOL (cobc) or no make here to compile the original with",
)
def test_the_original_compiled_does_what_its_recordings_say(example):
    built = subprocess.run(["make", "-C", example / "old"], capture_output=True)
    assert built.returncode == 0, built.stderr

    live = run(example, "start")
    assert live.exit_code == 0, live.output
    recorded = run(example, "start", "--record")
    assert recorded.exit_code == 0, recorded.output

    for kept in sorted((EXAMPLE / rebuild.CASES).glob("*.json")):
        again = example / rebuild.CASES / kept.name
        assert again.read_text() == kept.read_text(), kept.name


def test_a_small_fault_in_the_rebuild_is_shown_where_it_is(example):
    program = example / "new" / "parcels.py"
    was = "max(grams - 500, 0) + 99"
    assert was in program.read_text()
    program.write_text(program.read_text().replace(was, "max(grams - 500, 0)"))

    done = run(example, "start", "home", "--from-record")
    assert done.exit_code == 1
    [row] = done.stdout.splitlines()
    assert row.startswith("home\tdifferent\tstep 7, line 8: old '")
    assert "2.85'" in row and "2.50', and " in row

    shown = run(example, "show", "home", "--from-record", "--json")
    assert shown.exit_code == 1
    places = {found["place"] for found in json.loads(shown.stdout)}
    assert places == {"step 7", "file sent.txt"}


def test_a_requirement_with_no_case_is_found(example):
    (example / rebuild.CASES / "takings-too-big.toml").unlink()
    done = run(example, "check")
    assert (done.exit_code, done.stdout) == (
        1,
        f"{rebuild.CASES}\tcoverage\tno case proves takings.R2\n",
    )


def test_hidden_cases_are_counted_and_never_named(example, tmp_path):
    hidden = tmp_path / "keeper"
    shutil.copytree(example / rebuild.CASES, hidden)
    (hidden / "home.json").unlink()
    (hidden / "secret.toml").write_text("step = 1")

    done = run(example, "start", "--hidden", str(hidden), "--from-record", "-v")

    assert done.exit_code == 1
    assert done.stdout == (
        "postage\tsame 3\tdecided 0\tdifferent 0\tbroken 1\n"
        "takings\tsame 3\tdecided 0\tdifferent 0\tbroken 0\n"
    )
    assert done.stderr == (
        "Warning: 1 hidden file(s) are no case\n"
        "passed 6 of 7, and 1 could not be judged\n"
    )


def test_a_hidden_folder_in_the_repository_is_refused(example):
    done = run(example, "start", "--hidden", str(example / rebuild.CASES))
    assert done.exit_code == 2
    assert "inside the repository" in done.stderr


def test_a_sides_setup_and_records_are_run_around_its_program(small):
    root = small(
        "tr a-z A-Z <data.bin >out.bin; rm data.bin",
        "tr a-z A-Z <data.bin >out.bin; rm data.bin",
        'files = { "load.txt" = "abc" }\n',
        'setup = "rev load.txt >data.bin"\nrecords = "cat out.bin; echo $PROGRAM"\n',
    )
    shown = run(root, "show", "one", "--side", "new")
    assert shown.exit_code == 0, shown.output
    assert shown.stdout.splitlines() == [
        "file load.txt\t1\tabc",
        "file out.bin\t1\tCBA",
        "records\t1\tCBA",
        "end\t1\texit 0",
    ]


@pytest.mark.parametrize(
    ("old", "why"),
    [
        ("kill -9 $$", "the original: it crashed: signal 9"),
        ("sleep 60", "the original: it did not finish in the time a case has"),
    ],
)
def test_a_case_the_original_cannot_finish_is_broken(small, old, why):
    done = run(small(old, old), "start")
    assert (done.exit_code, done.stdout) == (1, f"one\tbroken\t{why}\n")


def test_an_original_that_never_does_the_same_twice_is_not_recorded(small):
    root = small("echo $$", "echo 1")
    done = run(root, "start", "--record")
    assert done.exit_code == 1
    assert done.stdout.startswith("one\tdifferent\ttwo runs of the original differ")
    assert not (root / rebuild.CASES / "one.json").exists()


def test_a_case_that_cannot_be_read_fails_the_run_and_is_named(small):
    root = small("echo 1", "echo 1")
    (root / rebuild.CASES / "two.toml").write_text("step = 1")
    done = run(root, "start")
    assert (done.exit_code, done.stdout) == (1, "one\tsame\t\n")
    assert "two.toml: it has `step`" in done.stderr
    assert run(root, "show", "two").exit_code == 1


def test_what_is_not_there_matches_nothing(small, tmp_path):
    root = small("echo 1", "echo 1")
    assert run(root, "start", "two").exit_code == 3
    assert run(root, "start", "--intent", "b").exit_code == 3
    assert run(root, "show", "two").exit_code == 3
    (tmp_path / "empty").mkdir()
    bare = run(tmp_path / "empty", "check")
    assert (bare.exit_code, bare.stdout) == (3, "")
    assert rebuild.SETTINGS in bare.stderr


def test_settings_that_cannot_be_used_say_why(small):
    root = small("echo 1", "echo 1", extra='record = "x"\n')
    done = run(root, "start")
    assert done.exit_code == 1
    assert "`record`" in done.stderr
