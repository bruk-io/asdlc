"""Run a repository's checks: one command line at a time, through the shell."""

import os
import subprocess
from pathlib import Path


def run(line: str, folder: Path) -> tuple[int, str]:
    """Run a command line as `sh -c <line>` in a folder.

    Give its exit status and what it printed, stdout and stderr together in the
    order they came. `PWD` is the folder, so that a shell started somewhere that
    reached it through a symlink does not print that path. A byte that is not
    UTF-8 is read as a replacement mark, and a check that reads stdin finds it
    empty.
    """
    done = subprocess.run(
        ["sh", "-c", line],
        cwd=folder,
        env={**os.environ, "PWD": str(folder)},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return done.returncode, done.stdout.decode(errors="replace")
