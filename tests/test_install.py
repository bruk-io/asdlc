"""The session-start install: real uv on this checkout, and its one decision.

`plugins/asdlc/scripts/install` is shell, because it runs before the package is
there. The first tests run it as a session would. The rest stand a recording `uv`
in for the real one, to show what it installs, and what it does when it cannot.
"""

import json
import os
import shutil
import subprocess
import time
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


def install(
    plugin: Path,
    home: Path,
    path: str,
    session: str = "s1",
    *args: str,
    source: str = "startup",
    pid: str | None = None,
    **extra: str,
):
    """Run the script as a session start would, with every folder under `home`.

    `pid` is the `CLAUDE_PID` the hook is given, and None leaves it unset.
    """
    (home / "tmp").mkdir(exist_ok=True)
    env = os.environ | {
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "CLAUDE_PLUGIN_DATA": str(home / "data"),
        "CLAUDE_ENV_FILE": str(home / "env"),
        "TMPDIR": str(home / "tmp"),
        "PATH": path,
        "UV_LOG": str(home / "uv.log"),
        "HOOK_LOG": str(home / "hook.log"),
    }
    env.pop("CLAUDE_PID", None)
    if pid is not None:
        env["CLAUDE_PID"] = pid
    return subprocess.run(
        [str(plugin / "scripts" / "install"), *args],
        input=json.dumps({"session_id": session, "source": source}),
        env=env | extra,
        capture_output=True,
        text=True,
    )


def folder_of(plugin: Path, home: Path) -> Path:
    """Return the plugin folder's place in the data folder."""
    done = subprocess.run(
        [str(plugin / "scripts" / "command"), "folder"],
        env=os.environ
        | {
            "CLAUDE_PLUGIN_ROOT": str(plugin),
            "CLAUDE_PLUGIN_DATA": str(home / "data"),
        },
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(done.stdout.strip())


def checkout_of(at: Path) -> Path:
    """Copy what a checkout holds to `at`, and give its plugin folder."""
    shutil.copytree(PLUGIN, at / "plugins" / "asdlc")
    shutil.copytree(
        ROOT / "src" / "asdlc",
        at / "src" / "asdlc",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in ("pyproject.toml", "README.md"):
        shutil.copy(ROOT / name, at / name)
    return at / "plugins" / "asdlc"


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
    own = folder_of(PLUGIN, tmp_path)
    assert (own / "installed").is_file()
    assert os.listdir(tmp_path / "tmp" / "asdlc-s1" / "bin") == ["asdlc"]


def test_a_checkout_installs_again_and_writes_nothing_into_itself(tmp_path):
    """Sessions that start together must not build in the tree they share.

    The second start builds from a copy of the first environment, which is then
    moved into its place, and the command in it has still to run.
    """
    plugin = checkout_of(tmp_path / "checkout")
    checkout = tmp_path / "checkout"
    before = sorted(path.relative_to(checkout) for path in checkout.rglob("*"))

    for session in ("s1", "s2"):
        done = install(plugin, tmp_path, os.environ["PATH"], session)
        assert (done.returncode, done.stdout) == (0, ""), done.stderr

    assert sorted(path.relative_to(checkout) for path in checkout.rglob("*")) == before
    own = folder_of(plugin, tmp_path)
    assert sorted(os.listdir(own)) == ["installed", "venv"]
    ran = subprocess.run(
        [str(own / "venv" / "bin" / "asdlc"), "version"],
        capture_output=True,
        text=True,
    )
    assert ran.stdout.strip() == version("asdlc"), ran.stderr

    # What a real build leaves is not taken for a change, so with no uv to
    # reinstall it the command is still current.
    message(install(plugin, tmp_path, SYSTEM, "s3"))
    assert is_current(plugin, tmp_path)


STAND_IN = """#!/bin/sh
# Records how uv was called, and leaves what the real one would: a python for
# `venv`, an asdlc beside it for `pip install`. The asdlc says what it was
# installed from, records a hook it is asked to run, and fails it on HOOK_FAILS.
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
    {
        echo '#!/bin/sh'
        echo "# from $last"
        echo '[ "$1" = hook ] || exit 0'
        echo '{ echo "$*"; cat; echo; } >>"$HOOK_LOG"'
        echo '[ -z "${HOOK_FAILS:-}" ]'
    } >"$bin/asdlc"
    chmod +x "$bin/asdlc"
fi
"""

BROKEN = "#!/bin/sh\necho 'no \"network\"' >&2\nexit 2\n"

FIRST = "1" * 12
SECOND = "2" * 12
THIRD = "3" * 12


@pytest.fixture
def stand_in(tmp_path: Path) -> str:
    """A PATH with the stand-in uv."""
    program(tmp_path / "stand-in" / "uv", STAND_IN)
    return f"{tmp_path / 'stand-in'}:{SYSTEM}"


def copy_of(at: Path) -> Path:
    """Copy the plugin's folder alone to `at`, as Claude Code installs it."""
    shutil.copytree(PLUGIN, at)
    return at


@pytest.fixture
def installed(tmp_path: Path, stand_in: str) -> tuple[Path, Path, str]:
    """An installed copy of the plugin, with a uv."""
    return copy_of(tmp_path / "cache" / FIRST), tmp_path, stand_in


def break_uv(home: Path) -> None:
    program(home / "stand-in" / "uv", BROKEN)


def installs(home: Path) -> list[str]:
    log = home / "uv.log"
    lines = log.read_text().splitlines() if log.exists() else []
    return [line for line in lines if line.startswith("pip install")]


def source_of(venv: Path) -> str:
    """Return the commit the stand-in's asdlc in `venv` was installed from."""
    return (venv / "bin" / "asdlc").read_text().splitlines()[1].rpartition("@")[2]


def session_source(home: Path, session: str) -> str:
    """Return the commit of the command first on the session's PATH."""
    copy = home / "tmp" / f"asdlc-{session}"
    assert f'export PATH="{copy}/bin:$PATH"' in (home / "env").read_text()
    return source_of(copy / "venv")


def message(done: subprocess.CompletedProcess[str]) -> str:
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)["systemMessage"]


def mark(venv_of: Path, when: int) -> None:
    os.utime(venv_of / "installed", (when, when))


def lose_python(venv: Path) -> None:
    """Point the environment's python at a file that is not there."""
    (venv / "bin" / "python").unlink()
    (venv / "bin" / "python").symlink_to(venv / "removed")


def earlier(home: Path, stand_in: str, commit: str, when: int) -> Path:
    """Install another plugin folder's command, marked at `when`, and give it."""
    plugin = copy_of(home / "cache" / commit)
    assert install(plugin, home, stand_in, "earlier").returncode == 0
    folder = folder_of(plugin, home)
    mark(folder, when)
    return folder


def old_layout(home: Path, commit: str) -> Path:
    """Put a command where the script before this one installed it."""
    venv = home / "data" / "asdlc" / "venv"
    program(venv / "bin" / "asdlc", f"#!/bin/sh\n# from x@{commit}\n")
    program(venv / "bin" / "python", "#!/bin/sh\n")
    return venv


@pytest.mark.parametrize("name", [FIRST, f"{FIRST}-ddc6e2b2", "a1" * 20])
def test_the_folders_commit_is_installed_once(tmp_path, stand_in, name):
    plugin = copy_of(tmp_path / "cache" / name)
    commit = name.partition("-")[0]

    first = install(plugin, tmp_path, stand_in)
    again = install(plugin, tmp_path, stand_in, "s2")

    assert (first.returncode, first.stdout) == (0, ""), first.stderr
    assert (again.returncode, again.stdout) == (0, ""), again.stderr
    [only] = installs(tmp_path)
    assert only.endswith(f" git+https://github.com/bruk-io/asdlc@{commit}")
    assert session_source(tmp_path, "s2") == commit


RELEASE = f"v{version('asdlc')}"


@pytest.mark.parametrize("name", ["asdlc", "2.0.4-dev", "1" * 11, "g" * 12])
def test_a_folder_that_names_no_commit_installs_the_release_once(
    tmp_path, stand_in, name
):
    """As claude.ai leaves it: the folder is named for the plugin.

    This also holds the release the script names to the package's version.
    """
    plugin = copy_of(tmp_path / "synced" / name)
    old_layout(tmp_path, SECOND)

    first = install(plugin, tmp_path, stand_in)
    again = install(plugin, tmp_path, stand_in, "s2")

    assert (first.returncode, first.stdout) == (0, ""), first.stderr
    assert (again.returncode, again.stdout) == (0, ""), again.stderr
    [only] = installs(tmp_path)
    assert only.endswith(f" git+https://github.com/bruk-io/asdlc@{RELEASE}")
    assert session_source(tmp_path, "s2") == RELEASE
    assert is_current(plugin, tmp_path)


def name_another_release(plugin: Path) -> None:
    """Update the plugin in place to a copy whose script names v9.9.9."""
    script = plugin / "scripts" / "install"
    text = script.read_text()
    assert f'release="{RELEASE}"' in text
    script.write_text(text.replace(f'release="{RELEASE}"', 'release="v9.9.9"'))


def test_a_folder_updated_in_place_installs_the_new_release(tmp_path, stand_in):
    plugin = copy_of(tmp_path / "synced" / "asdlc")
    install(plugin, tmp_path, stand_in)
    name_another_release(plugin)

    done = install(plugin, tmp_path, stand_in, "s2")

    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    assert session_source(tmp_path, "s2") == "v9.9.9"
    assert is_current(plugin, tmp_path)


def test_an_update_in_place_that_cannot_install_keeps_the_command_unmarked(
    tmp_path, stand_in
):
    plugin = copy_of(tmp_path / "synced" / "asdlc")
    install(plugin, tmp_path, stand_in)
    name_another_release(plugin)
    break_uv(tmp_path)

    said = message(install(plugin, tmp_path, stand_in, "s2"))

    assert "from an earlier install" in said
    assert session_source(tmp_path, "s2") == RELEASE
    assert not is_current(plugin, tmp_path)


@pytest.mark.parametrize("second", [f"cache/{SECOND}", f"other/{FIRST}"])
def test_another_folders_install_leaves_the_first_command(installed, second):
    plugin, home, path = installed
    install(plugin, home, path)
    command = folder_of(plugin, home) / "venv" / "bin" / "asdlc"
    before = (command.read_text(), command.stat().st_mtime_ns)

    other = copy_of(home / second)
    assert install(other, home, path, "s2").returncode == 0

    assert folder_of(other, home) != folder_of(plugin, home)
    assert (command.read_text(), command.stat().st_mtime_ns) == before


@pytest.mark.parametrize("uv", ["broken", "missing"])
@pytest.mark.parametrize("where", ["by", "asdlc/venv"])
def test_a_failed_install_uses_an_earlier_command_and_says_so(installed, where, uv):
    plugin, home, path = installed
    if where == "by":
        source = earlier(home, path, SECOND, 1_000) / "venv"
    else:
        source = old_layout(home, SECOND)
    if uv == "broken":
        break_uv(home)
    else:
        (home / "stand-in" / "uv").unlink()

    for session in ("s1", "s2"):
        done = install(plugin, home, path, session)

        said = message(done)
        assert f"uses the one in {folder_of(plugin, home) / 'venv'}" in said
        assert ('no "network"' if uv == "broken" else "uv is not installed") in said
        assert session_source(home, session) == SECOND
        assert not (folder_of(plugin, home) / "installed").exists()
    assert source_of(source) == SECOND


def test_the_next_start_replaces_the_earlier_command_and_nests_nothing(installed):
    plugin, home, path = installed
    old_layout(home, SECOND)
    break_uv(home)
    message(install(plugin, home, path))
    own = folder_of(plugin, home)
    # What a start that was stopped in the middle can leave.
    for left in ("venv.new", "venv.old"):
        program(own / left / "bin" / "asdlc", "#!/bin/sh\n")
    program(home / "stand-in" / "uv", STAND_IN)

    done = install(plugin, home, path, "s2")

    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    assert sorted(os.listdir(own)) == ["installed", "venv"]
    assert sorted(os.listdir(own / "venv")) == ["bin"]
    assert source_of(own / "venv") == FIRST
    assert session_source(home, "s2") == FIRST


def test_the_newest_earlier_command_whose_python_has_gone_is_passed_over(installed):
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)
    newest = earlier(home, path, THIRD, 2_000)
    lose_python(newest / "venv")
    break_uv(home)

    message(install(plugin, home, path))

    assert session_source(home, "s1") == SECOND


@pytest.mark.parametrize("uv", ["broken", "missing"])
def test_with_nothing_to_use_a_failed_install_is_reported(installed, uv):
    plugin, home, path = installed
    if uv == "broken":
        break_uv(home)
    else:
        (home / "stand-in" / "uv").unlink()

    done = install(plugin, home, path)

    assert (done.returncode, done.stdout) == (1, "")
    assert "its lint and its guard will not run" in done.stderr
    assert ("uv could not" if uv == "broken" else "uv is not installed") in done.stderr
    assert not (home / "env").exists()


def test_a_marked_folder_needs_no_uv(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    (home / "stand-in" / "uv").unlink()

    done = install(plugin, home, path, "s2")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert session_source(home, "s2") == FIRST


def test_a_marked_folder_whose_python_has_gone_is_installed_again(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    venv = folder_of(plugin, home) / "venv"
    lose_python(venv)

    again = install(plugin, home, path, "s2")

    assert (again.returncode, again.stdout) == (0, ""), again.stderr
    assert len(installs(home)) == 2
    assert os.access(venv / "bin" / "python", os.X_OK)
    assert (folder_of(plugin, home) / "installed").is_file()


def test_a_checkout_that_fails_to_install_keeps_its_own_command(tmp_path, stand_in):
    plugin = checkout_of(tmp_path / "checkout")
    assert install(plugin, tmp_path, stand_in).returncode == 0
    venv = folder_of(plugin, tmp_path) / "venv"
    command = (venv / "bin" / "asdlc").read_text()
    old_layout(tmp_path, SECOND)
    break_uv(tmp_path)

    done = install(plugin, tmp_path, stand_in, "s2")

    assert f"uses the one in {venv}" in message(done)
    assert (venv / "bin" / "asdlc").read_text() == command
    assert (tmp_path / "tmp" / "asdlc-s2" / "venv" / "bin" / "asdlc").read_text() == (
        command
    )
    assert sorted(os.listdir(venv.parent)) == ["installed", "venv"]


def test_an_earlier_command_that_cannot_be_copied_is_named_and_left_to_the_hooks(
    installed,
):
    plugin, home, path = installed
    source = earlier(home, path, SECOND, 1_000) / "venv"
    program(source / "unreadable", "").chmod(0)
    break_uv(home)

    done = install(plugin, home, path, source="resume", HOOK_FAILS="1")

    assert (done.returncode, done.stdout) == (1, "")
    assert f"Could not copy {source}" in done.stderr
    assert f"The hooks use the command at {source / 'bin' / 'asdlc'}" in done.stderr
    assert "A grant was not removed" in done.stderr
    assert not (folder_of(plugin, home) / "venv").exists()


def is_current(plugin: Path, home: Path) -> bool:
    """Ask `command current` of the plugin folder, which prints nothing."""
    done = subprocess.run(
        [str(plugin / "scripts" / "command"), "current"],
        env=os.environ
        | {
            "CLAUDE_PLUGIN_ROOT": str(plugin),
            "CLAUDE_PLUGIN_DATA": str(home / "data"),
        },
        capture_output=True,
        text=True,
    )
    assert (done.stdout, done.stderr) == ("", "")
    return done.returncode == 0


def test_a_folder_with_its_marked_command_is_current(installed):
    plugin, home, path = installed
    install(plugin, home, path)

    assert is_current(plugin, home)


@pytest.mark.parametrize("lost", ["the marker", "the python"])
def test_a_folder_without_its_marker_or_python_is_not_current(installed, lost):
    plugin, home, path = installed
    install(plugin, home, path)
    own = folder_of(plugin, home)
    if lost == "the marker":
        (own / "installed").unlink()
    else:
        lose_python(own / "venv")

    assert not is_current(plugin, home)


def test_another_folders_command_does_not_make_a_folder_current(installed):
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)

    assert not is_current(plugin, home)


def checkout(home: Path, stand_in: str) -> tuple[Path, Path]:
    """Install a checkout, and give its plugin folder and its place in the data."""
    plugin = checkout_of(home / "checkout")
    done = install(plugin, home, stand_in)
    assert done.returncode == 0, done.stderr
    return plugin, folder_of(plugin, home)


def change(home: Path, name: str) -> None:
    with (home / "checkout" / name).open("a") as file:
        file.write("\n# changed\n")


@pytest.mark.parametrize(
    "name", ["src/asdlc/cli.py", "src/asdlc/new.py", "pyproject.toml", "README.md"]
)
def test_a_failed_reinstall_of_changed_source_leaves_no_marker(
    tmp_path, stand_in, name
):
    plugin, own = checkout(tmp_path, stand_in)
    command = (own / "venv" / "bin" / "asdlc").read_text()
    newer = earlier(tmp_path, stand_in, SECOND, int(time.time()) + 1_000)
    change(tmp_path, name)
    break_uv(tmp_path)

    done = install(plugin, tmp_path, stand_in, "s2")

    assert f"uses the one in {own / 'venv'}" in message(done)
    assert not (own / "installed").exists()
    assert not is_current(plugin, tmp_path)
    assert (own / "venv" / "bin" / "asdlc").read_text() == command
    assert (tmp_path / "tmp" / "asdlc-s2" / "venv" / "bin" / "asdlc").read_text() == (
        command
    )
    assert source_of(newer / "venv") == SECOND


def test_a_failed_reinstall_of_unchanged_source_keeps_the_marker(tmp_path, stand_in):
    plugin, own = checkout(tmp_path, stand_in)
    cache = tmp_path / "checkout" / "src" / "asdlc" / "__pycache__"
    cache.mkdir()
    (cache / "cli.pyc").write_text("compiled")
    break_uv(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))

    assert is_current(plugin, tmp_path)


def test_what_a_build_writes_does_not_count_as_a_change(tmp_path, stand_in):
    # The stand-in has shifted its arguments by now, and keeps the source in `last`.
    builds = """
if [ -d "$last/src" ]; then
    mkdir -p "$last/src/asdlc.egg-info"
    echo built >"$last/src/asdlc.egg-info/PKG-INFO"
fi
"""
    program(tmp_path / "stand-in" / "uv", STAND_IN + builds)
    plugin, own = checkout(tmp_path, stand_in)
    assert (tmp_path / "data" / "asdlc" / "source" / "src" / "asdlc.egg-info").is_dir()
    break_uv(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))
    assert is_current(plugin, tmp_path)

    # The checkout's own, which appears and then changes.
    egg = tmp_path / "checkout" / "src" / "asdlc.egg-info"
    egg.mkdir()
    for session, text in (("s3", "one"), ("s4", "two")):
        (egg / "PKG-INFO").write_text(text)
        message(install(plugin, tmp_path, stand_in, session))
        assert is_current(plugin, tmp_path)


@pytest.mark.parametrize("changed", [True, False])
def test_a_held_lock_removes_only_a_stale_marker(tmp_path, stand_in, changed):
    plugin, own = checkout(tmp_path, stand_in)
    if changed:
        change(tmp_path, "src/asdlc/cli.py")
    hold_the_lock(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))

    assert waits(tmp_path) == 240
    assert (own / "installed").exists() != changed


def test_a_marker_with_no_sum_is_removed_from_a_checkout(tmp_path, stand_in):
    plugin, own = checkout(tmp_path, stand_in)
    (own / "installed").write_text("")
    break_uv(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))

    assert not (own / "installed").exists()


def test_a_restore_removes_no_marker_for_changed_source(tmp_path, stand_in):
    plugin, own = checkout(tmp_path, stand_in)
    before = (own / "installed").read_text()
    change(tmp_path, "src/asdlc/cli.py")

    done = install(plugin, tmp_path, stand_in, "s2", "restore")

    assert done.returncode == 0, done.stderr
    assert (own / "installed").read_text() == before


def test_an_installed_plugins_marker_is_empty(installed):
    plugin, home, path = installed
    install(plugin, home, path)

    assert (folder_of(plugin, home) / "installed").read_bytes() == b""


def revoked(home: Path) -> str:
    log = home / "hook.log"
    return log.read_text() if log.exists() else ""


@pytest.mark.parametrize("start", ["startup", "resume", "fork"])
def test_only_a_resume_removes_the_grants_with_its_input(installed, start):
    plugin, home, path = installed

    done = install(plugin, home, path, source=start)

    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    given = json.dumps({"session_id": "s1", "source": start})
    assert revoked(home) == (f"hook run revoke\n{given}\n" if start == "resume" else "")


def test_a_resume_that_cannot_install_removes_the_grants(installed):
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)
    break_uv(home)

    done = install(plugin, home, path, source="resume")

    assert "grant" not in message(done)
    assert revoked(home).startswith("hook run revoke\n")


@pytest.mark.parametrize("fails", ["the install", "nothing"])
def test_a_grant_that_is_not_removed_is_said_with_the_command_in_use(installed, fails):
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)
    if fails == "the install":
        break_uv(home)

    done = install(plugin, home, path, source="resume", HOOK_FAILS="1")

    said = message(done)
    assert "A grant was not removed" in said
    assert ("uses the one in" in said) == (fails == "the install")
    assert session_source(home, "s1") == (SECOND if fails == "the install" else FIRST)


def test_a_resume_with_no_command_says_the_grant_was_not_removed(installed):
    plugin, home, path = installed
    break_uv(home)

    done = install(plugin, home, path, source="resume")

    assert (done.returncode, done.stdout) == (1, "")
    assert "A grant was not removed" in done.stderr


def test_a_session_copy_that_fails_still_removes_the_grants(installed):
    plugin, home, path = installed
    (home / "file").write_text("")

    done = install(plugin, home, path, source="resume", TMPDIR=str(home / "file"))

    assert done.returncode == 1
    assert "Could not copy it" in done.stderr
    assert revoked(home).startswith("hook run revoke\n")


def hold_the_lock(home: Path) -> Path:
    """Hold the lock for a process that is running, and make waiting take no time."""
    program(home / "stand-in" / "sleep", '#!/bin/sh\necho >>"$UV_LOG.slept"\n')
    lock = home / "data" / "asdlc" / "lock"
    lock.mkdir(parents=True, exist_ok=True)
    (lock / "pid").write_text(f"{os.getpid()}\n")
    return lock


def waits(home: Path) -> int:
    return len((home / "uv.log.slept").read_text().splitlines())


def test_after_two_minutes_of_a_held_lock_an_earlier_command_is_used(installed):
    """240 waits of half a second, and then nothing is written in the data folder."""
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)
    calls = installs(home)
    lock = hold_the_lock(home)

    done = install(plugin, home, path, source="resume")

    said = message(done)
    assert f"Another session has held {lock} for two minutes" in said
    assert session_source(home, "s1") == SECOND
    assert waits(home) == 240
    assert installs(home) == calls
    assert not folder_of(plugin, home).exists()
    assert lock.exists()
    assert revoked(home).startswith("hook run revoke\n")


def test_a_held_lock_leaves_an_installed_folder_its_command(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    hold_the_lock(home)

    done = install(plugin, home, path, "s2")

    assert (done.returncode, done.stdout) == (0, ""), done.stderr
    assert session_source(home, "s2") == FIRST


def test_a_held_lock_with_no_command_is_reported(installed):
    plugin, home, path = installed
    lock = hold_the_lock(home)

    done = install(plugin, home, path, source="resume")

    assert (done.returncode, done.stdout) == (1, "")
    assert f"Another session has held {lock} for two minutes" in done.stderr
    assert "A grant was not removed" in done.stderr


def age(folder: Path, days: int) -> None:
    then = time.time() - days * 24 * 60 * 60
    os.utime(folder, (then, then))


def test_folders_no_session_has_started_from_for_30_days_are_removed(installed):
    plugin, home, path = installed
    stale = earlier(home, path, SECOND, 1_000)
    recent = earlier(home, path, THIRD, 2_000)
    install(plugin, home, path)
    own = folder_of(plugin, home)
    age(stale, 40)
    age(recent, 20)
    age(own, 40)

    assert install(plugin, home, path, "s2").returncode == 0

    assert not stale.exists()
    assert recent.exists()
    assert own.exists()
    assert time.time() - own.stat().st_mtime < 60


def test_the_last_one_installed_is_kept_however_old(installed):
    plugin, home, path = installed
    last = earlier(home, path, SECOND, 4_000_000_000)
    stale = earlier(home, path, THIRD, 1_000)
    age(last, 40)
    age(stale, 40)

    assert install(plugin, home, path).returncode == 0

    assert last.exists()
    assert not stale.exists()


def test_nothing_is_removed_by_a_start_with_no_command_of_its_own(installed):
    plugin, home, path = installed
    stale = earlier(home, path, SECOND, 1_000)
    age(stale, 40)
    program(home / "stand-in" / "uv", BROKEN)
    (home / "file").write_text("")

    done = install(plugin, home, path, TMPDIR=str(home / "file"))

    assert done.returncode == 1
    assert stale.exists()


def test_a_lock_whose_owner_has_gone_is_taken_over(installed):
    plugin, home, path = installed
    gone = subprocess.Popen(["true"])
    gone.wait()
    lock = home / "data" / "asdlc" / "lock"
    lock.mkdir(parents=True)
    (lock / "pid").write_text(f"{gone.pid}\n")

    assert install(plugin, home, path).returncode == 0
    assert not lock.exists()


def test_after_clear_the_new_session_gets_a_copy_with_nothing_installed(installed):
    """No uv and no git on PATH: restoring fetches and installs nothing."""
    plugin, home, path = installed
    earlier(home, path, SECOND, 1_000)
    calls = (home / "uv.log").read_text()

    done = install(plugin, home, SYSTEM, "s2", "restore", source="clear")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert session_source(home, "s2") == SECOND
    assert (home / "uv.log").read_text() == calls


def test_after_clear_with_nothing_installed_it_says_so(installed):
    plugin, home, _ = installed

    done = install(plugin, home, SYSTEM, "s2", "restore")

    assert done.returncode == 1
    assert "Nothing is installed" in done.stderr


def test_after_clear_a_dead_python_is_reported_and_nothing_is_installed(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    venv = folder_of(plugin, home) / "venv"
    lose_python(venv)
    calls = (home / "uv.log").read_text()

    done = install(plugin, home, path, "s2", "restore")

    assert (done.returncode, done.stdout) == (1, "")
    assert f"{venv / 'bin' / 'python'} is missing. Start a new session" in done.stderr
    assert (home / "uv.log").read_text() == calls


def test_neither_the_plugin_nor_its_marketplace_entry_names_a_version():
    """With a version named, a merge is not offered to an installed copy."""
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    [entry] = [each for each in market["plugins"] if each["name"] == "asdlc"]

    assert "version" not in manifest
    assert "version" not in entry


def nothing_to_install(home: Path) -> Path:
    """Put a hand-made install under `home`, for `restore` to copy."""
    venv = home / "data" / "asdlc" / "venv"
    program(venv / "bin" / "asdlc", "#!/bin/sh\n")
    program(venv / "bin" / "python", "#!/bin/sh\n")
    (home / "tmp").mkdir(exist_ok=True)
    return home / "tmp"


def earlier_copy(folder: Path) -> Path:
    """Lay `folder` out as the versions that wrote no marker did."""
    program(folder / "venv" / "bin" / "asdlc", "#!/bin/sh\n")
    (folder / "venv" / "pyvenv.cfg").write_text("relocatable = true\n")
    (folder / "bin").mkdir()
    (folder / "bin" / "asdlc").symlink_to("../venv/bin/asdlc")
    return folder


def contents(folder: Path) -> dict[str, str]:
    """Say what is under `folder`, following no link."""
    found = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            found[str(path.relative_to(folder))] = f"link to {os.readlink(path)}"
        else:
            text = path.read_text() if path.is_file() else "folder"
            found[str(path.relative_to(folder))] = text
    return found


def marker(folder: Path) -> tuple[str, list[str]]:
    """Give the name a copy's marker holds, and its process lines."""
    name, *lines = (folder / ".asdlc-copy").read_text().splitlines()
    return name, [line for line in lines if line.startswith("process ")]


def on_path(home: Path) -> Path:
    """Give the folder the last line of the env file puts first on PATH."""
    line = (home / "env").read_text().splitlines()[-1]
    return Path(line.removeprefix('export PATH="').removesuffix(':$PATH"'))


MODES = [(), ("restore",)]


@pytest.mark.parametrize("args", MODES, ids=["startup", "restore"])
@pytest.mark.parametrize("taken_by", ["a link", "a folder"])
def test_a_start_leaves_what_asdlc_did_not_make(installed, args, taken_by):
    plugin, home, path = installed
    temp = nothing_to_install(home)
    (temp / "asdlc-scratch").mkdir()
    (temp / "asdlc-scratch" / "notes").write_text("mine\n")
    (temp / "asdlc-eval-abc").mkdir()
    if taken_by == "a link":
        # What it points at looks like a copy, and the link still is not one.
        (temp / "asdlc-s1").symlink_to(earlier_copy(home / "elsewhere"))
    else:
        (temp / "asdlc-s1").mkdir()
        (temp / "asdlc-s1" / "notes").write_text("mine\n")
    for name in ("asdlc-scratch", "asdlc-eval-abc", "asdlc-s1"):
        os.utime(temp / name, (946684800, 946684800), follow_symlinks=False)
    before = contents(temp)
    elsewhere = contents(home / "elsewhere")

    done = install(plugin, home, path, "s1", *args)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert before.items() <= contents(temp).items()
    assert contents(home / "elsewhere") == elsewhere
    built = on_path(home).parent
    assert built.parent == temp
    assert built.name.startswith("asdlc-s1.new.")
    assert os.access(built / "bin" / "asdlc", os.X_OK)
    assert marker(built) == ("asdlc-s1", ["process unknown"])


@pytest.mark.parametrize(
    "spoil",
    [
        lambda copy: (copy / ".hidden").write_text(""),
        lambda copy: (copy / "bin" / "other").write_text(""),
        lambda copy: (copy / "venv" / "pyvenv.cfg").unlink(),
        lambda copy: (copy / ".asdlc-copy").write_text("asdlc-s2\n"),
    ],
    ids=["a hidden file", "more in bin", "no pyvenv.cfg", "another's marker"],
)
def test_a_folder_that_is_nearly_a_copy_is_left(tmp_path, spoil):
    copy = earlier_copy(nothing_to_install(tmp_path) / "asdlc-s1")
    spoil(copy)
    before = contents(copy)

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert contents(copy) == before
    assert on_path(tmp_path).parent.name.startswith("asdlc-s1.new.")


@pytest.mark.parametrize(
    ("pid", "line"),
    [("4321", "process 4321"), (None, "process unknown"), ("x1", "process unknown")],
)
def test_a_new_copy_has_a_marker(tmp_path, pid, line):
    temp = nothing_to_install(tmp_path)

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid=pid)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert os.listdir(temp) == ["asdlc-s1"]
    assert marker(temp / "asdlc-s1") == ("asdlc-s1", [line])
    lines = (temp / "asdlc-s1" / ".asdlc-copy").read_text().splitlines()
    on_linux = Path("/proc/self/ns/pid").exists()
    assert [word.split()[0] for word in lines[2:]] == (
        ["host", "namespace"] if on_linux else []
    )


def test_a_second_start_for_a_session_records_both_processes(tmp_path):
    temp = nothing_to_install(tmp_path)
    first, second = str(os.getpid()), str(os.getppid())
    install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid=first)

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid=second)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert os.listdir(temp) == ["asdlc-s1"]
    both = sorted([f"process {first}", f"process {second}"])
    assert marker(temp / "asdlc-s1") == ("asdlc-s1", both)


def test_an_earlier_copy_is_replaced_and_records_an_unknown_process(tmp_path):
    temp = nothing_to_install(tmp_path)
    earlier_copy(temp / "asdlc-s1")

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid="11")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert os.listdir(temp) == ["asdlc-s1"]
    assert not (temp / "asdlc-s1" / "venv" / "pyvenv.cfg").exists()
    assert marker(temp / "asdlc-s1") == (
        "asdlc-s1",
        ["process 11", "process unknown"],
    )


LONG_AGO = 946684800  # 2000-01-01, before any machine's last restart.


def gone() -> int:
    """Give the number of a process that has exited."""
    process = subprocess.Popen(["true"])
    process.wait()
    return process.pid


def origin() -> list[str]:
    """Give the marker's lines for where this machine's processes run."""
    if not Path("/proc/self/ns/pid").exists():
        return []
    host, namespace = os.uname().nodename, os.readlink("/proc/self/ns/pid")
    return [f"host {host}", f"namespace {namespace}"]


def marked_copy(
    folder: Path, *processes: object, where: list[str] | None = None
) -> Path:
    """Lay `folder` out as a copy whose marker records `processes`."""
    earlier_copy(folder)
    lines = [folder.name.partition(".new.")[0]]
    lines += [f"process {process}" for process in processes]
    lines += origin() if where is None else where
    (folder / ".asdlc-copy").write_text("".join(f"{line}\n" for line in lines))
    return folder


def unreadable_restart(home: Path) -> str:
    """Give a PATH on which the time of the last restart cannot be read."""
    for name in ("awk", "sysctl"):
        program(home / "no-restart-time" / name, "#!/bin/sh\nexit 1\n")
    return f"{home / 'no-restart-time'}:{SYSTEM}"


def start_another(home: Path, *args: str, path: str = SYSTEM) -> None:
    """Start session s2, which says nothing when it works."""
    done = install(PLUGIN, home, path, "s2", *args, pid=str(os.getpid()))
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


@pytest.mark.parametrize("args", MODES, ids=["startup", "restore"])
def test_a_copy_whose_processes_have_exited_is_removed(installed, args):
    plugin, home, path = installed
    temp = nothing_to_install(home)
    dead = marked_copy(temp / "asdlc-dead", gone(), gone())
    half_built = marked_copy(temp / "asdlc-half.new.abc123", gone())
    shared = marked_copy(temp / "asdlc-shared", gone(), os.getpid())
    kept = contents(shared)

    done = install(plugin, home, path, "s2", *args, pid=str(os.getpid()))

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert not dead.exists()
    assert not half_built.exists()
    assert contents(shared) == kept
    assert sorted(os.listdir(temp)) == ["asdlc-s2", "asdlc-shared"]


@pytest.mark.parametrize("made", ["now", "long ago"])
def test_a_copy_of_a_running_process_is_kept(tmp_path, made):
    copy = marked_copy(nothing_to_install(tmp_path) / "asdlc-s1", os.getpid())
    if made == "long ago":
        # Old, and no way to tell that the machine has restarted since.
        os.utime(copy, (LONG_AGO, LONG_AGO))
    before = contents(copy)

    path = unreadable_restart(tmp_path) if made == "long ago" else SYSTEM
    start_another(tmp_path, "restore", path=path)

    assert contents(copy) == before


@pytest.mark.parametrize(
    "lay_out",
    [
        lambda at: marked_copy(at, "unknown"),
        lambda at: marked_copy(at, gone(), "unknown"),
        lambda at: marked_copy(at),
        earlier_copy,
        lambda at: marked_copy(at, 1),
        lambda at: marked_copy(at, gone(), where=["host elsewhere", *origin()[1:]]),
        lambda at: marked_copy(at, gone(), where=[*origin()[:1], "namespace pid:[1]"]),
    ],
    ids=[
        "unknown process",
        "one of two unknown",
        "no process",
        "no marker",
        "another user's process",
        "another host",
        "another namespace",
    ],
)
def test_a_copy_that_may_be_in_use_is_kept(tmp_path, lay_out):
    temp = nothing_to_install(tmp_path)
    copy = lay_out(temp / "asdlc-s1")
    before = contents(copy)
    dead = marked_copy(temp / "asdlc-dead", gone())

    start_another(tmp_path, "restore")

    assert contents(copy) == before
    assert not dead.exists()


@pytest.mark.parametrize(
    "lay_out",
    [
        earlier_copy,
        lambda at: marked_copy(at, "unknown"),
        lambda at: marked_copy(at, 1),
    ],
    ids=["no marker", "unknown process", "a number in use again"],
)
def test_a_copy_made_before_the_last_restart_is_removed(tmp_path, lay_out):
    temp = nothing_to_install(tmp_path)
    old = lay_out(temp / "asdlc-old")
    os.utime(old, (LONG_AGO, LONG_AGO))
    new = lay_out(temp / "asdlc-new")
    before = contents(new)

    start_another(tmp_path, "restore")

    assert not old.exists()
    assert contents(new) == before


@pytest.mark.parametrize(
    "lay_out",
    [earlier_copy, marked_copy, lambda at: marked_copy(at, "unknown")],
    ids=["no marker", "no process", "unknown process"],
)
def test_with_no_restart_time_a_copy_with_no_process_is_kept(tmp_path, lay_out):
    temp = nothing_to_install(tmp_path)
    copy = lay_out(temp / "asdlc-s1")
    os.utime(copy, (LONG_AGO, LONG_AGO))
    before = contents(copy)
    dead = marked_copy(temp / "asdlc-dead", gone())

    start_another(tmp_path, "restore", path=unreadable_restart(tmp_path))

    assert contents(copy) == before
    assert not dead.exists()


def test_a_start_that_gives_up_on_the_lock_removes_no_other_copy(installed):
    plugin, home, path = installed
    install(plugin, home, path)
    dead = marked_copy(home / "tmp" / "asdlc-dead", gone())
    hold_the_lock(home)

    done = install(plugin, home, path, "s2")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert dead.exists()


def test_a_new_marker_leaves_out_a_process_that_has_exited(tmp_path):
    temp = nothing_to_install(tmp_path)
    marked_copy(temp / "asdlc-s1", gone(), os.getpid(), "unknown")

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid="1")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert marker(temp / "asdlc-s1") == (
        "asdlc-s1",
        sorted(["process 1", f"process {os.getpid()}", "process unknown"]),
    )


def test_a_marker_from_elsewhere_is_recorded_as_an_unknown_process(tmp_path):
    temp = nothing_to_install(tmp_path)
    marked_copy(temp / "asdlc-s1", gone(), where=["host elsewhere"])

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid="1")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert marker(temp / "asdlc-s1") == (
        "asdlc-s1",
        ["process 1", "process unknown"],
    )


def test_replacing_a_copy_from_before_the_restart_adds_no_unknown_process(tmp_path):
    temp = nothing_to_install(tmp_path)
    old = earlier_copy(temp / "asdlc-s1")
    os.utime(old, (LONG_AGO, LONG_AGO))

    done = install(PLUGIN, tmp_path, SYSTEM, "s1", "restore", pid="1")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert marker(temp / "asdlc-s1") == ("asdlc-s1", ["process 1"])


def test_a_copy_that_cannot_be_removed_does_not_fail_the_start(tmp_path):
    dead = marked_copy(nothing_to_install(tmp_path) / "asdlc-dead", gone())
    dead.joinpath("venv").chmod(0o500)

    try:
        start_another(tmp_path, "restore")

        assert (dead / "venv" / "pyvenv.cfg").exists()
    finally:
        dead.joinpath("venv").chmod(0o700)


def test_the_install_runs_on_startup_resume_and_fork_and_not_on_clear_or_compact():
    registered = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    started = registered["hooks"]["SessionStart"]
    runs = {
        entry["matcher"]: entry["hooks"][0]["command"].partition("/scripts/")[2]
        for entry in started
        if "scripts/install" in entry["hooks"][0]["command"]
    }

    assert runs == {"startup|resume|fork": 'install"', "clear": 'install" restore'}


@pytest.mark.parametrize(
    "name", [".DS_Store", "asdlc/.cli.py.swp", "asdlc/cli.py~", "asdlc/#cli.py#"]
)
def test_what_a_browser_or_an_editor_leaves_does_not_count_as_a_change(
    tmp_path, stand_in, name
):
    plugin, own = checkout(tmp_path, stand_in)
    (tmp_path / "checkout" / "src" / name).write_text("left behind")
    break_uv(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))

    assert is_current(plugin, tmp_path)


def test_a_checkouts_marker_is_never_there_without_its_sum(tmp_path, stand_in):
    """A `cksum` that looks for the marker while the sum is being worked out."""
    plugin = checkout_of(tmp_path / "checkout")
    own = folder_of(plugin, tmp_path)
    seen = tmp_path / "seen"
    program(
        tmp_path / "stand-in" / "cksum",
        f'#!/bin/sh\n[ ! -f "{own}/installed" ] || [ -s "{own}/installed" ] ||\n'
        f'    echo empty >>"{seen}"\nexec /usr/bin/cksum "$@"\n',
    )

    install(plugin, tmp_path, stand_in)

    assert (own / "installed").read_text()
    assert not seen.exists()


def test_a_marker_written_while_a_start_waited_is_removed_when_stale(
    tmp_path, stand_in
):
    """The start that holds the lock marks an older source, then lets the lock go."""
    plugin, own = checkout(tmp_path, stand_in)
    old = (own / "installed").read_text()
    (own / "installed").unlink()
    change(tmp_path, "src/asdlc/cli.py")
    lock = hold_the_lock(tmp_path)
    program(
        tmp_path / "stand-in" / "sleep",
        f'#!/bin/sh\nprintf \'{old.strip()}\\n\' >"{own}/installed"\nrm -rf "{lock}"\n',
    )
    break_uv(tmp_path)

    message(install(plugin, tmp_path, stand_in, "s2"))

    assert not (own / "installed").exists()
