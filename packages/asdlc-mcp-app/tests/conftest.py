"""A stand-in for `asdlc`, and the server started as Claude Desktop starts it.

The files in `printed/` are what the real `asdlc` printed with `--json` for
`branch list`, `branch show spec/claims`, `document list`,
`document show intent/claims/spec.md` and
`branch set spec/claims --message "Why two?"`. They were made on 2027-01-02, at commit
d8c6d6a, in a throwaway test at the root of this repository: on the `remote` and `gh`
fixtures of `tests/conftest.py`, with `propose` of `tests/test_review.py` opening a
pull request that revises the claims spec. Make them again that way when a shape
changes.
"""

import json
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

PRINTED = Path(__file__).parent / "printed"

type Ask = Callable[..., dict]
type Start = Callable[[dict], Ask]

STAND_IN = f"""#!{sys.executable}
import json, os, pathlib, sys
here = pathlib.Path(__file__).parent
with (here / "calls").open("a") as calls:
    calls.write(json.dumps([sys.argv[1:], os.environ["PATH"]]) + "\\n")
if (here / "warns").exists():
    print((here / "warns").read_text(), file=sys.stderr)
if (here / "fails").exists():
    sys.exit("Error: " + (here / "fails").read_text())
if (here / "prints").exists():
    sys.exit(print((here / "prints").read_text()))
printed = pathlib.Path({str(PRINTED)!r}) / f"{{sys.argv[1]}}-{{sys.argv[2]}}.json"
print(printed.read_text(), end="")
"""


@dataclass(frozen=True)
class StandIn:
    """Where the stand-in is, beside a `git` and a `gh` that do nothing.

    A file `fails` beside it makes it fail with what the file says, `warns` has it
    warn, and `prints` has it print that in place of a recorded answer.
    """

    folder: Path

    @property
    def flags(self) -> list[str]:
        """Give the flags that point the app at the three programs."""
        names = ("asdlc", "git", "gh")
        return [part for n in names for part in (f"--{n}", str(self.folder / n))]

    def calls(self) -> list[list[str]]:
        """Give the arguments of each call it took, oldest first."""
        lines = (self.folder / "calls").read_text().splitlines()
        return [json.loads(line)[0] for line in lines]


@pytest.fixture
def asdlc(tmp_path: Path) -> StandIn:
    """Put a stand-in for `asdlc` in a folder that is not on `PATH`."""
    folder = tmp_path / "programs"
    folder.mkdir()
    for name, text in {"asdlc": STAND_IN, "git": "#!", "gh": "#!"}.items():
        (folder / name).write_text(text)
        (folder / name).chmod(0o755)
    return StandIn(folder)


@pytest.fixture
def start(asdlc: StandIn, tmp_path: Path) -> Iterator[Start]:
    """Give a function that starts the server for a client with these capabilities.

    The server gets the `PATH` of an app started from the macOS Dock.
    """
    started = []
    checkout = tmp_path / "claims"
    checkout.mkdir()

    def connect(capabilities: dict) -> Ask:
        run = "from asdlc_mcp_app.server import main; main()"
        server = subprocess.Popen(
            [sys.executable, "-c", run, "--repository", str(checkout), *asdlc.flags],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            env={"PATH": "/usr/bin:/bin"},
        )
        started.append(server)

        def send(message: dict) -> None:
            server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            server.stdin.flush()

        def ask(method: str, **params: object) -> dict:
            send({"id": 1, "method": method, "params": params})
            return json.loads(server.stdout.readline())["result"]

        ask(
            "initialize",
            protocolVersion="2025-06-18",
            capabilities=capabilities,
            clientInfo={"name": "test", "version": "0"},
        )
        send({"method": "notifications/initialized"})
        return ask

    yield connect
    for server in started:
        server.communicate(timeout=10)
