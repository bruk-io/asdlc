"""Running `asdlc`: what it is asked, what comes back, and what is said on failure."""

import ast
import json
from pathlib import Path

import pytest

import asdlc_mcp_app
from asdlc_mcp_app.command import Failed, Programs, run
from tests.conftest import PRINTED, StandIn

ROOT = Path("/a/checkout")
STARTS = {"subprocess", "multiprocessing", "pty", "os.system", "os.popen"}
CONNECTS = {"socket", "ssl", "http", "urllib", "httpx", "requests", "anyio", "asyncio"}


def programs(stand_in: StandIn, **other: str) -> Programs:
    given = {name: str(stand_in.folder / name) for name in ("asdlc", "git", "gh")}
    return Programs(**given | other)


def test_it_gives_what_asdlc_printed_and_warned_of(asdlc: StandIn) -> None:
    (asdlc.folder / "warns").write_text("origin could not be fetched")
    answer = run(programs(asdlc), ROOT, "document", "show", "--", "-x")

    assert answer.found == json.loads((PRINTED / "document-show.json").read_text())
    assert answer.warning == "origin could not be fetched"
    sent = ["document", "show", "--json", "--root", str(ROOT), "--", "-x"]
    assert asdlc.calls() == [sent]


def test_asdlc_finds_the_git_and_gh_that_were_named(asdlc: StandIn) -> None:
    run(programs(asdlc), ROOT, "branch", "list")
    path = json.loads((asdlc.folder / "calls").read_text())[1]
    assert path.split(":")[:2] == [str(asdlc.folder)] * 2


@pytest.mark.parametrize("name", ["asdlc", "git", "gh"])
def test_a_program_that_is_missing_is_named_with_its_setting(
    asdlc: StandIn, name: str
) -> None:
    with pytest.raises(Failed, match=rf"program {name} .* '/no/{name}'.* --{name} "):
        run(programs(asdlc, **{name: f"/no/{name}"}), ROOT, "branch", "list")


def test_what_asdlc_says_when_it_fails_is_passed_on(asdlc: StandIn) -> None:
    (asdlc.folder / "fails").write_text("GitHub did not give the list")
    with pytest.raises(Failed, match="GitHub did not give the list"):
        run(programs(asdlc), ROOT, "branch", "list")


def test_what_is_not_json_is_a_failure(asdlc: StandIn) -> None:
    (asdlc.folder / "prints").write_text("")
    with pytest.raises(Failed, match="other than JSON"):
        run(programs(asdlc), ROOT, "branch", "list")


def test_a_file_that_cannot_be_run_is_a_failure(asdlc: StandIn) -> None:
    (asdlc.folder / "asdlc").write_text("#!/no/such/python\n")
    with pytest.raises(Failed, match="could not be run"):
        run(programs(asdlc), ROOT, "branch", "list")


def uses(module: Path) -> set[str]:
    """Give each name a module imports, and each `os.<name>` it uses."""
    found = set()
    for node in ast.walk(ast.parse(module.read_text())):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            found |= {node.module} | {f"{node.module}.{a.name}" for a in node.names}
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            found.add(f"{node.value.id}.{node.attr}")
    return found | {name.split(".")[0] for name in found}


def test_one_module_starts_programs_and_none_connects_or_imports_asdlc() -> None:
    modules = {
        path.name: uses(path) for path in Path(*asdlc_mcp_app.__path__).rglob("*.py")
    }
    starts = {
        name
        for name, used in modules.items()
        if used & STARTS or any(u.startswith(("os.exec", "os.spawn")) for u in used)
    }
    assert starts == {"command.py"}
    assert not [name for name, used in modules.items() if used & CONNECTS]
    assert not [name for name, used in modules.items() if "asdlc" in used]
