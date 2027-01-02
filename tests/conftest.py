import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_auto_num_workers() -> int:
    """Say how many workers `-n auto` starts: one a processor, and eight at most.

    Nearly all of a test's time here is starting git, and past eight workers the
    starts get in each other's way: on a machine with 28 processors the suite
    takes 8 seconds with 8 workers and 14 with 28.
    """
    return min(os.cpu_count() or 1, 8)


@pytest.fixture(scope="session", autouse=True)
def _no_background_git() -> Iterator[None]:
    """Stop git maintaining a repository in the background after a commit.

    Git runs `maintenance run --auto` detached after a commit, so it can still be
    writing to a template's .git while a test copies it, and the copy fails on a
    lock file that vanished mid-copy. The environment reaches every git a test
    starts, asdlc's own included.
    """
    with pytest.MonkeyPatch.context() as patch:
        settings = {"maintenance.auto": "false", "gc.auto": "0"}
        patch.setenv("GIT_CONFIG_COUNT", str(len(settings)))
        for index, (key, value) in enumerate(settings.items()):
            patch.setenv(f"GIT_CONFIG_KEY_{index}", key)
            patch.setenv(f"GIT_CONFIG_VALUE_{index}", value)
        yield


def git(root: Path, *args: str) -> str:
    command = [
        "git",
        "-C",
        str(root),
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.com",
        *args,
    ]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def not_utf8(entry: Path) -> None:
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_bytes(b"\xff\xfe")


def dangling(entry: Path) -> None:
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.symlink_to("no-such-file")


def folder(entry: Path) -> None:
    entry.mkdir(parents=True)


def locked(entry: Path) -> None:
    """Make a file nobody may read. Root reads it all the same, so it skips there."""
    if os.geteuid() == 0:
        pytest.skip("root may read any file")
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text("---\nkind: task\n---\n")
    entry.chmod(0o000)


# Each way an entry under `intent/` named `.md` cannot be read.
UNREADABLE = [not_utf8, dangling, folder, locked]


def ran_without_traceback(done) -> None:
    """Check that a command run in process ended by its own exit, with no error."""
    assert done.exception is None or isinstance(done.exception, SystemExit), done
    assert "Traceback" not in done.output


@pytest.fixture
def example() -> Path:
    """The worked example: four intents, two replacing a requirement of the first."""
    return ROOT / "examples" / "claims"


@pytest.fixture(scope="session")
def repository_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """What `repository` copies. Git makes it once a session, and no test changes it."""
    root = tmp_path_factory.mktemp("repository-template").resolve()
    git(root, "init", "-q", "-b", "main")
    intent = root / "intent" / "claims" / "intent.md"
    intent.parent.mkdir(parents=True)
    intent.write_text("---\nkind: intent\nauthor: a\n---\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "intent")
    return root


@pytest.fixture
def repository(repository_template: Path, tmp_path: Path) -> Path:
    """A git repository whose main holds one accepted intent.

    It is a copy of one git made earlier in the session, file for file, so making
    it starts no process. The test owns the copy.
    """
    root = tmp_path.resolve()
    shutil.copytree(repository_template, root, dirs_exist_ok=True)
    return root


def task_text(step: int, requirement: str, size: int, title: str) -> str:
    """Give a task document as `asdlc task new` writes its frontmatter."""
    front = f"kind: task\nstep: {step}\ndelivers: [{requirement}]\nsize: {size}\n"
    return f"---\n{front}---\n# Task: {title}\n"


# What the remote's main holds: one intent with its spec, its plan and two tasks
# that depend on nothing, one of size 2 and one of size 8, and the checks.
ACCEPTED = {
    "intent/claims/intent.md": "---\nkind: intent\nauthor: a\n---\n# Intent: claims\n",
    "intent/claims/spec.md": (
        "---\nkind: spec\n---\n# Spec: claims\n### R1: one\n### R2: two\n"
    ),
    "intent/claims/plan.md": (
        "---\nkind: plan\n---\n# Plan: claims\n"
        "## Files that change\n- api/status.py (new)\n## Order of work\n"
        "### Step 1: the endpoint\n- delivers: R1\n"
        "### Step 2: the panel\n- delivers: R2\n"
    ),
    "intent/claims/tasks/01-endpoint/task.md": task_text(1, "R1", 2, "the endpoint"),
    "intent/claims/tasks/02-panel/task.md": task_text(2, "R2", 8, "the panel"),
    ".asdlc/checks": "echo checked\n",
}


def commit_files(root: Path, texts: dict[str, str], subject: str) -> None:
    """Write files into a working tree and commit them."""
    for relative, text in texts.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", subject)


def clone_of(
    origin: Path, folder: Path, *flags: str, address: str | None = None
) -> Path:
    """Clone a bare repository into a new folder, with a name and an email set.

    `flags` are more flags for `git clone`, and `address` is what to clone from
    when that is not the repository's path: `--depth` is ignored for a path, so
    it needs a `file://` address.

    The clone's `asdlc.gh` names `gh/gh` beside the bare repository. Nothing is
    there until the `gh` fixture puts its stand-in there, so a command run on the
    clone finds no `gh` at all, and never starts the one this machine has.
    """
    settings = {
        "user.name": "Dana",
        "user.email": "dana@example.com",
        "asdlc.gh": str(origin.parent / "gh" / "gh"),
    }
    kept = [word for key in settings for word in ("-c", f"{key}={settings[key]}")]
    source = address or str(origin)
    git(origin.parent, "clone", "-q", *flags, *kept, source, str(folder))
    return folder


# The flags of each kind of clone that does not fetch every branch.
NARROW = {"single-branch": ("--single-branch",), "depth-1": ("--depth", "1")}


def narrow_clone(remote: Path, kind: str) -> Path:
    """Give a clone of the `remote` fixture's origin of a kind in `NARROW`.

    The remote's main gets a second commit first, so that a `--depth 1` clone
    holds less history than there is.
    """
    origin = remote.parent / "origin.git"
    seeder = clone_of(origin, remote.parent / "seeder")
    commit_files(seeder, {"older.txt": "older\n"}, "more history")
    git(seeder, "push", "-q", "origin", "main")
    address = origin.as_uri()
    folder = remote.parent / "narrow"
    return clone_of(origin, folder, *NARROW[kind], address=address)


def second_clone(remote: Path) -> Path:
    """Give another clone of the `remote` fixture's origin, beside the first."""
    return clone_of(remote.parent / "origin.git", remote.parent / "second")


@pytest.fixture
def unwritable(remote: Path) -> Iterator[Callable[..., None]]:
    """Give a way to put a name git cannot create onto a branch of the remote.

    Calling it commits `api/keep` to the remote's main and brings that into the
    `remote` clone, so that `api/` is a folder in its checkout. It then pushes
    `name`, whose bytes need not be UTF-8, to `branch`, and takes away the right
    to write in `api/`, until the test ends. So git in that clone cannot create
    the name, on any file system. `mode` is git's: `120000` is a symbolic link.

    A branch other than main gets `api/keep` in the same commit as the name,
    with the content main has, so that a switch to it leaves that file alone.
    Root writes in any folder, so the test skips there.
    """
    if os.geteuid() == 0:
        pytest.skip("root may write in any folder")
    api = remote / "api"

    def put(
        branch: str = "main",
        name: bytes = b"api/caf\xe9.py",
        mode: str = "100644",
    ) -> None:
        namer = clone_of(remote.parent / "origin.git", remote.parent / "namer")
        commit_files(namer, {"api/keep": "keep\n"}, "keep api")
        git(namer, "push", "-q", "origin", "main")
        git(remote, "pull", "-q", "--ff-only", "origin", "main")
        if branch != "main":
            git(namer, "switch", "-q", "-c", "named", f"origin/{branch}")
            (namer / "api").mkdir(exist_ok=True)
            (namer / "api" / "keep").write_text("keep\n")
            git(namer, "add", "api/keep")
        # The name is put in the index alone: no file of that name is on disk.
        blob = git(namer, "hash-object", "-w", "api/keep").strip()
        entry = f"{mode} {blob}\t".encode() + name + b"\0"
        command = ["git", "-C", str(namer), "update-index", "-z", "--index-info"]
        subprocess.run(command, input=entry, check=True)
        git(namer, "commit", "-q", "-m", "a name that is not UTF-8")
        git(namer, "push", "-q", "origin", f"HEAD:{branch}")
        api.chmod(0o500)

    yield put
    if api.exists():
        api.chmod(0o755)


@pytest.fixture(scope="session")
def remote_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """What `remote` copies: a bare repository and a clone of it, in one folder.

    Git makes them once a session, and no test changes them.
    """
    base = tmp_path_factory.mktemp("remote-template").resolve()
    origin = base / "origin.git"
    git(base, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = base / "seed"
    git(base, "init", "-q", "-b", "main", str(seed))
    commit_files(seed, ACCEPTED, "claims, accepted")
    git(seed, "push", "-q", str(origin), "main")
    shutil.rmtree(seed)
    clone_of(origin, base / "clone")
    return base


@pytest.fixture
def remote(remote_template: Path, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A clone whose `origin` is a bare repository beside it, on disk.

    The remote's main holds `ACCEPTED`, in one commit, and the clone is on main at
    that commit. Nothing here reaches the network.

    Both are a copy of what git made earlier in the session, file for file, so
    making them starts no process. The one thing a copy gets wrong is a path
    written into the clone's configuration: its `origin` and its `asdlc.gh` name
    the folder they were made in, so they are pointed at the copy.
    """
    base = tmp_path_factory.mktemp("remote").resolve()
    shutil.copytree(remote_template, base, dirs_exist_ok=True)
    settings = base / "clone" / ".git" / "config"
    settings.write_text(settings.read_text().replace(str(remote_template), str(base)))
    return base / "clone"


# A stand-in for `gh`, as a shell script: it answers the calls asdlc makes and no
# others. Those are `pr ready` and REST calls through `gh api`, each named where the
# script names its call. It is plain sh with sed, grep and sort, so that a copy can go
# into an eval case's scaffold, where no Python can be started.
GH_STAND_IN = r"""#!/bin/sh
# A stand-in for gh. Its files are beside it:
#   pulls.json  the open pull requests, as a JSON array with one row to a line,
#               each row in the shape GitHub's REST API gives one
#   calls       one line for each call: its arguments, tab-separated, and for a
#               comment read from stdin, the comment as one more field
#   intent.json what a repository's main holds at intent; with no such file,
#               the answer is a 404
#   main.json   a repository's main branch; with no such file, a 404
#   comments-N.json  the comments on pull request N; with no such file, none
#   checks.json the check runs of every commit; with no such file, none
#   fail        when it holds the name of a call (list, comments, checks, pull, page,
#               create, comment, ready, merge, intent or main), that call fails
case $0 in
*/*) here=${0%/*} ;;
*) here=. ;;
esac
pulls="$here/pulls.json"
route='repos/{owner}/{repo}/pulls'
tab=$(printf '\t')
newline='
'

flat() {
    # Put any text on one line, in $flat: a backslash, a tab and a newline each
    # become two characters. Most arguments hold none of the three, and one
    # that holds none starts no process.
    case $1 in
    *\\* | *"$tab"* | *"$newline"*)
        flat=$(printf '%s\n' "$1" |
            sed -e 's/\\/\\\\/g' -e "s/$tab/\\\\t/g" |
            sed -e ':a' -e '$!N' -e '$!ba' -e 's/\n/\\n/g')
        ;;
    *) flat=$1 ;;
    esac
}

rows() {
    [ -f "$pulls" ] || return 0
    sed -n -e 's/,$//' -e '/^{/p' "$pulls"
}

save() {
    {
        printf '[\n'
        sed -e '$!s/$/,/'
        printf ']\n'
    } >"$pulls.new" && mv "$pulls.new" "$pulls"
}

refuse() {
    echo "gh stand-in: $1" >&2
    exit 1
}

line=
for argument in "$@"; do
    flat "$argument"
    line="${line:+$line$tab}$flat"
done
case " $* " in
*" body=@- "*)
    flat "$(cat)"
    line="$line$tab$flat"
    ;;
esac
printf '%s\n' "$line" >>"$here/calls"

# Name the call: an `api` call by its method and route, a `pr` call by its
# subcommand. What a call does not use is left empty.
call=
method=GET
path=
head=
draft=false
if [ "$1" = api ]; then
    shift
    while [ $# -gt 0 ]; do
        case "$1" in
        -X)
            method=$2
            shift
            ;;
        -f | -F)
            case "$2" in
            head=*) head=${2#head=} ;;
            draft=*) draft=${2#draft=} ;;
            esac
            shift
            ;;
        --paginate) ;;
        -*) refuse "no answer for the flag $1" ;;
        *) path=$1 ;;
        esac
        shift
    done
    case "$method $path" in
    "GET $route?state=open&per_page=100") call=list ;;
    "GET ${route%/pulls}/issues/"*"/comments?per_page=100")
        call=comments
        number=${path%/comments*}
        number=${number##*/}
        ;;
    "GET ${route%/pulls}/commits/"*"/check-runs?filter=all&per_page=100")
        call=checks
        ;;
    "GET ${route%/pulls}") call=page ;;
    "GET $route/"*)
        call=pull
        number=${path##*/}
        ;;
    "GET repos/"*"/contents/intent?ref=main") call=intent ;;
    "GET repos/"*"/branches/main") call=main ;;
    "PUT $route/"*"/merge") call=merge ;;
    "POST $route") call=create ;;
    "POST ${route%/pulls}/issues/"*"/comments")
        call=comment
        number=${path%/comments}
        number=${number##*/}
        ;;
    *) refuse "no answer for: api -X $method $path" ;;
    esac
elif [ "$1" = pr ]; then
    case "$2" in
    ready)
        call=ready
        number=$3
        ;;
    esac
fi
[ -n "$call" ] || refuse "no answer for: $*"

if [ -f "$here/fail" ] && [ "$(cat "$here/fail")" = "$call" ]; then
    refuse "told to fail on $call"
fi

case "$call" in
list)
    cat "$pulls"
    ;;
comments)
    if [ -f "$here/comments-$number.json" ]; then
        cat "$here/comments-$number.json"
    else
        echo '[]'
    fi
    ;;
checks)
    if [ -f "$here/checks.json" ]; then
        cat "$here/checks.json"
    else
        echo '{"total_count": 0, "check_runs": []}'
    fi
    ;;
page)
    echo '{"html_url": "https://example.invalid"}'
    ;;
pull)
    if ! rows | grep "\"number\": ${number}[,}]"; then
        echo "gh: Not Found (HTTP 404)" >&2
        exit 1
    fi
    ;;
intent | main)
    if [ ! -f "$here/$call.json" ]; then
        echo "gh: Not Found (HTTP 404)" >&2
        exit 1
    fi
    cat "$here/$call.json"
    ;;
merge)
    echo '{"sha": "merged", "merged": true}'
    ;;
create)
    [ -n "$head" ] || refuse "a pull request needs head"
    if rows | grep -F -q "\"head\": {\"ref\": \"$head\"}"; then
        refuse "a pull request for $head is already open"
    fi
    last=$(rows | sed -n 's/.*"number": \([0-9][0-9]*\).*/\1/p' | sort -n | tail -1)
    number=$((${last:-0} + 1))
    link="https://example.invalid/pull/$number"
    row=$(printf '{"head": {"ref": "%s"}, "draft": %s, ' "$head" "$draft")
    row="$row$(printf '"number": %s, "html_url": "%s"}' "$number" "$link")"
    {
        rows
        printf '%s\n' "$row"
    } | save
    printf '%s\n' "$row"
    ;;
comment | ready)
    mine="\"number\": ${number}[,}]"
    rows | grep -q "$mine" || refuse "no open pull request $number"
    if [ "$call" = ready ]; then
        draft=false
        case " $* " in
        *" --undo "*) draft=true ;;
        esac
        rows | sed -e "/$mine/s/\"draft\": [a-z]*/\"draft\": $draft/" | save
    fi
    ;;
esac
"""


@dataclass(frozen=True)
class Gh:
    """Where the stand-in for `gh` keeps its files: all beside the clone."""

    program: Path
    pulls: Path  # the open pull requests, as JSON
    calls: Path  # one line for each call it took
    fail: Path  # names the call that is to fail, when there is one
    intent: Path  # what `main` holds at `intent`; absent is a 404
    main: Path  # the `main` branch; absent is a 404


def pull_row(branch: str, number: int, draft: bool = False) -> dict[str, object]:
    """Give an open pull request as GitHub's REST API gives one, in part."""
    link = f"https://example.invalid/pull/{number}"
    return {"head": {"ref": branch}, "draft": draft, "number": number, "html_url": link}


def item_row(
    branch: str,
    number: int,
    commit: str = "c1",
    *,
    title: str = "",
    base: str = "main",
    owner: str = "o",
    clean: bool | None = True,
) -> dict[str, object]:
    """Give an open pull request with what a review of it needs.

    `owner` is whose repository its branch is in. The one it is opened on is `o/r`.
    `clean` is whether GitHub says it merges without a conflict.
    """
    head = {"ref": branch, "sha": commit, "repo": {"full_name": f"{owner}/r"}}
    into = {"ref": base, "repo": {"full_name": "o/r"}}
    about = {"title": title, "state": "open", "mergeable": clean}
    return pull_row(branch, number) | {"head": head, "base": into, **about}


def write_checks(gh: Gh, **conclusions: str | None) -> None:
    """Set the check runs of every commit, by name; None is one still running."""
    runs = [
        {"id": at, "name": name, "conclusion": ended, "check_suite": {"id": 1}}
        for at, (name, ended) in enumerate(conclusions.items())
    ]
    answer = {"total_count": len(runs), "check_runs": runs}
    (gh.program.parent / "checks.json").write_text(json.dumps(answer))


def write_comments(gh: Gh, number: int, *bodies: str) -> None:
    """Set the comments on a pull request, oldest first."""
    rows = [
        {
            "user": {"login": "dana"},
            "created_at": "2026-01-02T03:04:05Z",
            "body": body,
            "html_url": f"https://example.invalid/pull/{number}#{index}",
        }
        for index, body in enumerate(bodies)
    ]
    (gh.program.parent / f"comments-{number}.json").write_text(json.dumps(rows))


def write_pulls(gh: Gh, *rows: dict[str, object]) -> None:
    """Set the open pull requests the stand-in holds, one row to a line."""
    lines = ",\n".join(json.dumps(row) for row in rows)
    gh.pulls.write_text(f"[\n{lines}\n]\n" if rows else "[\n]\n")


def held_pulls(gh: Gh) -> list[dict[str, object]]:
    """Read the open pull requests the stand-in holds."""
    return json.loads(gh.pulls.read_text())


_PLAIN = {"\\\\": "\\", "\\t": "\t", "\\n": "\n"}


def calls(gh: Gh) -> list[list[str]]:
    """Give each call the stand-in took, oldest first: its arguments as given.

    A comment read from stdin is one more argument at the end, without the
    newlines it ended with.
    """
    lines = gh.calls.read_bytes().decode().split("\n")[:-1]
    return [
        [
            re.sub(r"\\[\\tn]", lambda found: _PLAIN[found[0]], field)
            for field in line.split("\t")
        ]
        for line in lines
    ]


@pytest.fixture
def gh(remote: Path) -> Gh:
    """A stand-in for `gh` that the `remote` clone runs, through `asdlc.gh`.

    It holds no pull request to begin with. Its script, its JSON file and its
    record are in a folder beside the clone, so the clone's working tree stays
    clean. The clone's `asdlc.gh` names the script already, and so does that of
    a clone `second_clone` makes: without this fixture nothing is at that path.
    """
    folder = remote.parent / "gh"
    folder.mkdir()
    stand_in = Gh(
        program=folder / "gh",
        pulls=folder / "pulls.json",
        calls=folder / "calls",
        fail=folder / "fail",
        intent=folder / "intent.json",
        main=folder / "main.json",
    )
    stand_in.program.write_text(GH_STAND_IN)
    stand_in.program.chmod(0o755)
    stand_in.calls.write_text("")
    write_pulls(stand_in)
    return stand_in
