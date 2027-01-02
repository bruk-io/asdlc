"""Runs `asdlc`, the one way the app learns of documents.

No other module here starts a program.
"""

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

_LIMIT = 120.0


class Failed(Exception):
    """What was asked of `asdlc` was not done, with the words that say why."""


@dataclass(frozen=True)
class Programs:
    """Where the programs are: a name that is on `PATH`, or a full path.

    An app started from the macOS Dock does not get the shell's `PATH`.
    """

    asdlc: str = "asdlc"
    git: str = "git"
    gh: str = "gh"


@dataclass(frozen=True)
class Answer:
    """What `asdlc` printed, and what it warned of, such as a fetch that failed."""

    found: object
    warning: str


def _path(programs: Programs) -> str:
    """Give a `PATH` on which `asdlc` finds the `git` and `gh` that were named."""
    named = [Path(each).parent for each in (programs.git, programs.gh) if "/" in each]
    return os.pathsep.join([*map(str, named), os.environ.get("PATH", os.defpath)])


def run(programs: Programs, root: Path, noun: str, verb: str, *rest: str) -> Answer:
    """Run an `asdlc` command on a checkout and read the JSON it prints.

    `rest` is its flags, then `--` and its target, so that no target is read as a flag.

    Raises:
        Failed: a program is not there, or `asdlc` failed, took too long or printed
            no JSON.
    """
    path = _path(programs)
    for name in ("asdlc", "git", "gh"):
        given = getattr(programs, name)
        if shutil.which(given, path=path) is None:
            raise Failed(
                f"The program {name} was not found at '{given}'. Give its full path "
                f"with --{name} where this app is set up."
            )
    command = [programs.asdlc, noun, verb, "--json", "--root", str(root), *rest]
    try:
        done = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PATH": path},
            timeout=_LIMIT,
        )
    except subprocess.TimeoutExpired:
        raise Failed(f"asdlc gave no answer in {_LIMIT:.0f} seconds.") from None
    except OSError as problem:
        raise Failed(f"asdlc could not be run: {problem}") from problem
    said = done.stderr.strip()
    if done.returncode != 0:
        raise Failed(said or f"asdlc failed with status {done.returncode}.")
    try:
        return Answer(json.loads(done.stdout), said)
    except ValueError:
        raise Failed("asdlc printed something other than JSON.") from None
