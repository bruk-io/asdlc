"""The session-start install: real uv on this checkout, and its one decision.

`plugins/asdlc/scripts/install` is shell, because it runs before the package is
there. The first test runs it as a session would. The rest stand a recording `uv`
in for the real one, to show when the script asks for an install.
"""

import json
import os
import shutil
import subprocess
from importlib.metadata import version
from pathlib import Path

import pytest

from tests.conftest import ROOT

PLUGIN = ROOT / "plugins" / "asdlc"
SYSTEM = "/usr/bin:/bin"


def program(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return path


def install(plugin: Path, home: Path, path: str, session: str = "s1", *args: str):
    """Run the script as a session start would, with every folder under `home`.

    The stand-in `git` answers `ls-remote` with the commit in `home/main`, and
    fails, as git does offline, when there is none.
    """
    (home / "tmp").mkdir(exist_ok=True)
    env = os.environ | {
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "CLAUDE_PLUGIN_DATA": str(home / "data"),
        "CLAUDE_ENV_FILE": str(home / "env"),
        "TMPDIR": str(home / "tmp"),
        "PATH": path,
        "UV_LOG": str(home / "uv.log"),
        "MAIN": str(home / "main"),
    }
    return subprocess.run(
        [str(plugin / "scripts" / "install"), *args],
        input=json.dumps({"session_id": session, "source": "startup"}),
        env=env,
        capture_output=True,
        text=True,
    )


def test_a_session_runs_the_package_it_shipped_ahead_of_an_older_asdlc(tmp_path):
    done = install(PLUGIN, tmp_path, os.environ["PATH"])
    assert (done.returncode, done.stdout) == (0, ""), done.stderr

    older = program(tmp_path / "older" / "asdlc", "#!/bin/sh\necho old\n")
    path = f"{older.parent}:{os.environ['PATH']}"
    ran = subprocess.run(
        ["sh", "-c", f'. "{tmp_path / "env"}"; command -v asdlc; asdlc version'],
        env=os.environ | {"PATH": path},
        capture_output=True,
        text=True,
    )
    found, printed = ran.stdout.strip().split("\n")
    assert found == str(tmp_path / "tmp" / "asdlc-s1" / "bin" / "asdlc")
    assert printed == version("asdlc")

    # The hooks call the copy that outlasts the session, and python is not shadowed.
    assert (tmp_path / "data" / "asdlc" / "venv" / "bin" / "asdlc").is_file()
    assert os.listdir(tmp_path / "tmp" / "asdlc-s1" / "bin") == ["asdlc"]


def test_installing_from_a_checkout_writes_nothing_into_it(tmp_path):
    """Sessions that start together must not build in the tree they share.

    Each has a lock of its own, so a build that wrote into the checkout would be
    written over by the next one. Some of those sessions then got no command.
    """
    checkout = tmp_path / "checkout"
    shutil.copytree(PLUGIN, checkout / "plugins" / "asdlc")
    shutil.copytree(
        ROOT / "src" / "asdlc",
        checkout / "src" / "asdlc",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in ("pyproject.toml", "README.md"):
        shutil.copy(ROOT / name, checkout / name)
    before = sorted(path.relative_to(checkout) for path in checkout.rglob("*"))

    done = install(checkout / "plugins" / "asdlc", tmp_path, os.environ["PATH"])

    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    assert sorted(path.relative_to(checkout) for path in checkout.rglob("*")) == before
    assert (tmp_path / "tmp" / "asdlc-s1" / "bin" / "asdlc").exists()


STAND_IN = """#!/bin/sh
# Records how uv was called, and leaves what the real one would: a python for
# `venv`, an asdlc beside it for `pip install`.
echo "$*" >>"$UV_LOG"
for last; do :; done
if [ "$1" = venv ]; then
    mkdir -p "$last/bin"
    printf '#!/bin/sh\\n' >"$last/bin/python"
    chmod +x "$last/bin/python"
fi
if [ "$1" = pip ]; then
    while [ "$#" -gt 0 ]; do
        [ "$1" = --python ] && bin="$(dirname "$2")"
        shift
    done
    printf '#!/bin/sh\\necho stand-in\\n' >"$bin/asdlc"
    chmod +x "$bin/asdlc"
fi
"""


GIT = """#!/bin/sh
# Answers `git ls-remote <repository> <ref>` with the commit in $MAIN, if any.
[ "$1" = ls-remote ] && [ -s "$MAIN" ] || exit 128
printf '%s\\trefs/heads/%s\\n' "$(cat "$MAIN")" "$3"
"""

FIRST = "1" * 40
SECOND = "2" * 40


def main_at(home: Path, commit: str | None) -> None:
    """Move main to `commit`, or make the repository unreachable with None."""
    (home / "main").unlink(missing_ok=True)
    if commit is not None:
        (home / "main").write_text(commit)


@pytest.fixture
def installed(tmp_path: Path) -> tuple[Path, Path, str]:
    """A copy of the plugin's folder alone, as installed, with a uv and a git."""
    plugin = tmp_path / "cache" / "asdlc"
    shutil.copytree(PLUGIN, plugin)
    program(tmp_path / "stand-in" / "uv", STAND_IN)
    program(tmp_path / "stand-in" / "git", GIT)
    main_at(tmp_path, FIRST)
    return plugin, tmp_path, f"{tmp_path / 'stand-in'}:{SYSTEM}"


def installs(home: Path) -> list[str]:
    log = home / "uv.log"
    lines = log.read_text().splitlines() if log.exists() else []
    return [line for line in lines if line.startswith("pip install")]


def test_an_installed_plugin_fetches_the_commit_main_names_once(installed):
    plugin, home, path = installed
    wanted = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())

    first = install(plugin, home, path)
    assert (first.returncode, first.stdout) == (0, ""), first.stderr
    assert len(installs(home)) == 1
    assert installs(home)[0].endswith(f"git+https://github.com/bruk-io/asdlc@{FIRST}")
    stamp = home / "data" / "asdlc" / "installed"
    assert stamp.read_text().strip() == f"{wanted['version']} {FIRST}"

    again = install(plugin, home, path, session="s2")
    assert again.returncode == 0, again.stderr
    assert len(installs(home)) == 1
    assert (home / "tmp" / "asdlc-s2" / "bin" / "asdlc").exists()


def test_an_installed_plugin_installs_again_when_its_version_moves(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    (home / "data" / "asdlc" / "installed").write_text("0.0.1\n")

    assert install(plugin, home, path).returncode == 0
    assert len(installs(home)) == 2


def test_an_installed_plugin_installs_again_when_main_moves(installed):
    """A merge to main reaches the next session without the version moving."""
    plugin, home, path = installed
    install(plugin, home, path)
    main_at(home, SECOND)

    assert install(plugin, home, path, session="s2").returncode == 0
    assert len(installs(home)) == 2
    assert installs(home)[1].endswith(f"@{SECOND}")


def test_an_install_is_kept_when_the_repository_cannot_be_reached(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    main_at(home, None)

    kept = install(plugin, home, path, session="s2")
    assert (kept.returncode, kept.stdout) == (0, ""), kept.stderr
    assert len(installs(home)) == 1
    assert (home / "tmp" / "asdlc-s2" / "bin" / "asdlc").exists()


def lose_python(home: Path) -> Path:
    """Point the install's python at a file that is not there, and give it back."""
    python = home / "data" / "asdlc" / "venv" / "bin" / "python"
    python.unlink()
    python.symlink_to(home / "removed" / "python")
    return python


def test_an_install_whose_python_has_gone_is_made_again(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    python = lose_python(home)

    again = install(plugin, home, path, session="s2")

    assert (again.returncode, again.stdout) == (0, ""), again.stderr
    assert len(installs(home)) == 2
    assert os.access(python, os.X_OK)
    copy = home / "tmp" / "asdlc-s2"
    assert os.access(copy / "bin" / "asdlc", os.X_OK)
    assert os.access(copy / "venv" / "bin" / "python", os.X_OK)


def test_a_dead_python_offline_is_installed_from_the_branch(installed):
    """The old stamp names a commit, and that commit is not what gets installed."""
    plugin, home, path = installed
    install(plugin, home, path)
    stamp = home / "data" / "asdlc" / "installed"
    version = stamp.read_text().split()[0]
    lose_python(home)
    main_at(home, None)

    again = install(plugin, home, path, session="s2")

    assert again.returncode == 0, again.stderr
    assert len(installs(home)) == 2
    assert installs(home)[1].endswith("git+https://github.com/bruk-io/asdlc@main")
    assert stamp.read_text() == f"{version}\n"


def test_a_dead_python_that_uv_cannot_replace_is_reported(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    lose_python(home)
    program(home / "stand-in" / "uv", "#!/bin/sh\necho no-python >&2\nexit 2\n")

    done = install(plugin, home, path, session="s2")

    assert (done.returncode, done.stdout) == (1, "")
    assert "uv could not make an environment" in done.stderr
    assert "no-python" in done.stderr


def test_after_clear_a_dead_python_is_reported_and_nothing_is_installed(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    python = lose_python(home)
    calls = (home / "uv.log").read_text()

    done = install(plugin, home, path, "s2", "restore")

    assert (done.returncode, done.stdout) == (1, "")
    assert f"{python} is missing. Start a new session" in done.stderr
    assert (home / "uv.log").read_text() == calls


def test_with_no_install_and_no_repository_it_tries_the_branch(installed):
    """The install then fails or not as uv does; the next session reached fixes it."""
    plugin, home, path = installed
    main_at(home, None)

    assert install(plugin, home, path).returncode == 0
    assert installs(home)[0].endswith("git+https://github.com/bruk-io/asdlc@main")
    main_at(home, FIRST)
    assert install(plugin, home, path, session="s2").returncode == 0
    assert len(installs(home)) == 2


def test_a_lock_whose_owner_has_gone_is_taken_over(installed):
    plugin, home, path = installed
    gone = subprocess.Popen(["true"])
    gone.wait()
    lock = home / "data" / "asdlc" / "lock"
    lock.mkdir(parents=True)
    (lock / "pid").write_text(f"{gone.pid}\n")

    assert install(plugin, home, path).returncode == 0
    assert not lock.exists()


def test_without_uv_it_says_why_and_puts_nothing_on_stdout(installed):
    plugin, home, _ = installed
    bare = home / "bare"
    bare.mkdir()
    (bare / "cat").symlink_to(shutil.which("cat"))
    done = install(plugin, home, str(bare))
    assert (done.returncode, done.stdout) == (1, "")
    assert "uv is not installed" in done.stderr
    assert "its lint and its guard will not run" in done.stderr


def test_after_clear_the_new_session_gets_a_copy_with_nothing_installed(tmp_path):
    """No uv and no git on PATH: restoring fetches and installs nothing."""
    venv = tmp_path / "data" / "asdlc" / "venv"
    program(venv / "bin" / "asdlc", "#!/bin/sh\n")
    program(venv / "bin" / "python", "#!/bin/sh\n")

    done = install(PLUGIN, tmp_path, SYSTEM, "s2", "restore")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert (tmp_path / "tmp" / "asdlc-s2" / "bin" / "asdlc").exists()
    assert "asdlc-s2/bin" in (tmp_path / "env").read_text()


def test_after_clear_with_nothing_installed_it_says_so(tmp_path):
    done = install(PLUGIN, tmp_path, SYSTEM, "s2", "restore")

    assert done.returncode == 1
    assert "Nothing is installed" in done.stderr


def test_the_install_runs_on_startup_resume_and_fork_and_not_on_clear_or_compact():
    registered = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    started = registered["hooks"]["SessionStart"]
    runs = {
        entry["matcher"]: entry["hooks"][0]["command"].partition("/scripts/")[2]
        for entry in started
        if "scripts/install" in entry["hooks"][0]["command"]
    }

    assert runs == {"startup|resume|fork": 'install"', "clear": 'install" restore'}
