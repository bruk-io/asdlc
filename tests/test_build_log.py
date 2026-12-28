"""`fun/build-log/data/collect`, run whole on an empty set of transcripts."""

import json
import os
import subprocess
import sys
from pathlib import Path

from tests.conftest import ROOT

COLLECT = ROOT / "fun" / "build-log" / "data" / "collect"


def collect(tmp_path: Path, *flags: str, **env: str):
    """Run `collect` with a `gh` that is signed out."""
    for name in ("repo", "transcripts", "home", "bin"):
        (tmp_path / name).mkdir()
    gh = tmp_path / "bin" / "gh"
    gh.write_text("#!/bin/sh\necho 'gh: not signed in' >&2\nexit 4\n")
    gh.chmod(0o755)
    out = tmp_path / "data.json"
    done = subprocess.run(
        [
            sys.executable,
            str(COLLECT),
            str(out),
            "--repo",
            str(tmp_path / "repo"),
            "--transcripts",
            str(tmp_path / "transcripts"),
            *flags,
        ],
        capture_output=True,
        text=True,
        env=os.environ
        | {
            "HOME": str(tmp_path / "home"),
            "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}",
        }
        | env,
    )
    return done, out


def test_a_gh_that_fails_is_said_and_the_data_is_still_written(tmp_path):
    done, out = collect(tmp_path, "--owner", "Sam")

    assert done.returncode == 0, done.stderr
    assert "`gh pr list` failed" in done.stderr
    assert "gh: not signed in" in done.stderr
    assert json.loads(out.read_text())["prs"] == []


def test_private_data_is_refused_when_asserts_are_stripped(tmp_path):
    done, out = collect(tmp_path, "--owner", "sam@example.com", PYTHONOPTIMIZE="1")

    assert done.returncode != 0
    assert "Nothing written: found '@' in the data" in done.stderr
    assert not out.exists()
