"""An eval case: one real task, and what an acceptable result of it looks like.

A case is a TOML file, `.asdlc/evals/<name>.toml`, that a person reads and may
edit. The standard library reads TOML and does not write it, so the little that a
case holds is written here.
"""

import json
import posixpath
import tomllib
from collections.abc import Collection, Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import Any

from asdlc.domain import shell

FOLDER = ".asdlc/evals"
RECORD = ".asdlc/eval-results.jsonl"
_LISTS = ("checks", "may_change", "grading", "allow")
CEILING = 15.0
RUN_LIMIT = 4.0
# Held back from the ceiling: `claude` looks at its budget between turns only.
RESERVE = 1.0
LEAST = 0.5
# How much of the end of what a program printed is kept to say why it failed.
TAIL = 300
TOOLS = "Bash,Read,Edit,Write,Glob,Grep,Skill"
_PASSED_ON = ("HOME", "USER", "PATH", "TMPDIR", "LANG")
# Keys of a project's settings that would give a run more than it is meant to have.
_WIDENS = ("allow", "defaultMode", "additionalDirectories")
# A word holding one of these is not the name the shell looks up.
_NOT_A_NAME = frozenset("$*?[")
_ESCAPES = {"\\": "\\\\", '"': '\\"', "\r": "\\r"}


@dataclass(frozen=True)
class Case:
    """One task replayed.

    The run starts at the commit `start` and is given `prompt`. It passes when
    every line of `checks` exits 0 and it changed no file outside `may_change`.
    The files in `grading`, as they are at the commit `graded_at`, are added only
    after the run.
    """

    name: str
    prompt: str
    start: str
    checks: tuple[str, ...]
    may_change: tuple[str, ...]
    graded_at: str = ""
    grading: tuple[str, ...] = ()
    allow: tuple[str, ...] = ()  # commands a run may use besides the checks


def _escaped(character: str) -> str:
    if found := _ESCAPES.get(character):
        return found
    code = ord(character)
    if (code < 32 and character not in "\n\t") or code == 127:
        return f"\\u{code:04X}"
    return character


def _text(value: str) -> str:
    """Write a TOML string; one of several lines stays on several lines."""
    body = "".join(map(_escaped, value))
    # A newline straight after the opening quotes is not part of the string.
    return f'"""\n{body}"""' if "\n" in value else f'"{body}"'


def _list(values: Sequence[str]) -> str:
    if not values:
        return "[]"
    return "[\n" + "".join(f"    {_text(value)},\n" for value in values) + "]"


def written(case: Case) -> str:
    """Give the text of a case's file."""
    lines = [
        f"from = {_text(case.start)}",
        f"prompt = {_text(case.prompt)}",
        f"checks = {_list(case.checks)}",
        f"may_change = {_list(case.may_change)}",
        f"graded_at = {_text(case.graded_at)}",
        f"grading = {_list(case.grading)}",
        f"allow = {_list(case.allow)}",
    ]
    return "\n".join(lines) + "\n"


def read(name: str, text: str) -> Case | str:
    """Read a case's file; give what is wrong with it when it is not one."""
    try:
        held = tomllib.loads(text)
    except tomllib.TOMLDecodeError as problem:
        return f"it is not TOML: {problem}"
    for key in ("from", "prompt"):
        if not isinstance(held.get(key), str) or not held[key].strip():
            return f"it has no `{key}`"
    lists = {key: held.get(key, []) for key in _LISTS}
    for key, values in lists.items():
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            return f"`{key}` is not a list of strings"
    for key in ("checks", "may_change"):
        if not lists[key]:
            return f"it has no `{key}`, so nothing would judge a run"
    graded_at = held.get("graded_at", "")
    if not isinstance(graded_at, str) or (lists["grading"] and not graded_at):
        return "it has `grading` files and no `graded_at` commit to take them from"
    return Case(
        name,
        held["prompt"],
        held["from"],
        tuple(lists["checks"]),
        tuple(lists["may_change"]),
        graded_at,
        tuple(lists["grading"]),
        tuple(lists["allow"]),
    )


def _is_test(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return (
        "tests" in parts[:-1]
        or "test" in parts[:-1]
        or parts[-1].startswith("test_")
        or PurePosixPath(path).stem.endswith(("_test", ".test", ".spec"))
    )


def task_prompt(task_id: str, task: str) -> str:
    """Give the prompt for a task's case: its task.md, and where the rest is."""
    slug = task_id.partition("/")[0]
    return (
        f"Build the task {task_id}. Its plan and spec are under intent/{slug}/. "
        f"Change the files in this folder, and add the tests the task asks for.\n\n"
        f"{task}"
    )


# A pull request's words are often of what was done, which a run could take as done.
_NOT_YET = (
    "Make the change described below in this folder, and add tests for it. "
    "It is not made yet."
)


@dataclass(frozen=True)
class Span:
    """Where a case starts, and the two commits whose changes it is made from."""

    start: str
    before: str
    after: str


def span(
    left: str,
    merge: str,
    tip: str,
    bases: Sequence[str],
    merged_parents: Sequence[str],
    main_since: Sequence[str],
) -> Span | str:
    """Decide where a merged pull request's case starts; say why when it cannot.

    `left` is where the branch left main and `tip` is its last commit. `bases`
    are the best common commits of the merge's parents, `merged_parents` the
    parents of the branch's own merge commits, and `main_since` the commits of
    main that `left` does not reach. Main was merged in when one of those parents
    is one of those commits: a best common commit that differs from `left` does
    not show it, since a branch stacked on another can have one.
    """
    if not set(merged_parents) & set(main_since):
        return Span(left, f"{merge}^1", merge)
    if len(bases) == 1:
        return Span(bases[0], bases[0], tip)
    return (
        "main was merged into the pull request's branch, which has no one newest "
        f"commit of main: {', '.join(bases)}; no case is written"
    )


@dataclass(frozen=True)
class Merged:
    """A merged pull request, as much as a case is made from."""

    number: int
    branch: str
    title: str
    body: str
    start: str  # the commit a run starts at
    graded_at: str  # the commit its grading files are taken from
    changed: tuple[tuple[str, str], ...]  # (status letter, path)
    task: str | None  # its task.md at `start`, when it built a task


def drafted(name: str, pull: Merged, checks: Sequence[str]) -> Case:
    """Make a case from a merged pull request, for a person to read over."""
    if pull.task is None:
        prompt = f"{_NOT_YET}\n\n{pull.title}\n\n{pull.body}".strip()
    else:
        prompt = task_prompt(pull.branch.removeprefix("task/"), pull.task)
    changed = tuple(path for _, path in pull.changed)
    tests = tuple(
        path for status, path in pull.changed if status != "D" and _is_test(path)
    )
    return Case(name, prompt, pull.start, tuple(checks), changed, pull.graded_at, tests)


def environment(environ: Mapping[str, str]) -> dict[str, str]:
    """Give the variables a run and its checks get: nothing a shell exported."""
    kept = {name: environ[name] for name in _PASSED_ON if name in environ}
    return kept | {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def command(
    program: str, case: Case, plugin: str, limit: float, model: str = ""
) -> list[str]:
    """Give the command for one run, as `docs/eval-isolation.md` records it."""
    allowed = [f"Bash({line}:*)" for line in (*case.checks, *case.allow)]
    return [
        program,
        *("-p", case.prompt),
        *("--setting-sources", "project"),
        "--strict-mcp-config",
        *("--permission-mode", "default"),
        *("--tools", TOOLS),
        *("--allowedTools", "Edit(./**)", *allowed),
        *("--disallowedTools", "Edit(./.claude/**)", "Edit(./.git/**)"),
        *("--plugin-dir", plugin),
        *("--max-budget-usd", f"{limit:.2f}"),
        *("--output-format", "stream-json", "--verbose"),
        *(("--model", model) if model else ()),
    ]


def run_limit(spent: float, ceiling: float = CEILING) -> float | None:
    """Give the most the next run may cost; None when none may start."""
    limit = min(RUN_LIMIT, ceiling - spent - RESERVE)
    return limit if limit >= LEAST else None


def settings_problem(text: str | None) -> str | None:
    """Say why a project's `.claude/settings.json` keeps a run from being limited."""
    if text is None:
        return None
    try:
        held = json.loads(text)
        permissions = held.get("permissions", {})
        found = [f"permissions.{key}" for key in _WIDENS if permissions.get(key)]
        found += ["env"] if held.get("env") else []
    except ValueError, AttributeError:
        return ".claude/settings.json cannot be read, so what it allows is not known"
    if not found:
        return None
    return (
        f".claude/settings.json sets {', '.join(found)}, which would give a run more "
        "than the case allows"
    )


def _events(lines: Sequence[str]) -> list[dict[str, Any]]:
    events = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def descendants(listing: str, pid: int) -> tuple[int, ...]:
    """Give every process that descends from one, each parent before its children.

    `listing` is what `ps -A -o pid=,ppid=` printed. A line that is not two
    numbers is passed over. `pid` itself is not given.
    """
    children: dict[int, list[int]] = {}
    for line in listing.splitlines():
        try:
            child, parent = map(int, line.split())
        except ValueError:
            continue
        children.setdefault(parent, []).append(child)
    # A pid used again while `ps` ran could make a circle: each is given once.
    found, seen = [pid], {pid}
    for parent in found:
        new = [child for child in children.get(parent, []) if child not in seen]
        found += new
        seen.update(new)
    return tuple(found[1:])


def isolation_problem(line: str) -> str | None:
    """Say what a line of a run's output shows is not isolated; None when nothing."""
    for event in _events([line]):
        if event.get("type") != "system" or event.get("subtype") != "init":
            continue
        if event.get("permissionMode") != "default":
            return f"the run's permission mode is {event.get('permissionMode')!r}"
        if event.get("mcp_servers") != []:
            return "the run has MCP servers"
        extra = set(event.get("tools") or ()) - set(TOOLS.split(","))
        if extra:
            return f"the run has tools it was not given: {', '.join(sorted(extra))}"
    return None


@dataclass(frozen=True)
class Ended:
    """What a run's output says of how it went."""

    started: bool  # it said how it was set up
    cost: float | None
    error: str
    model: str = ""


def ended(lines: Sequence[str]) -> Ended:
    """Read a run's output: whether it started, what it cost, and how it ended."""
    events = _events(lines)
    inits = [e for e in events if e.get("subtype") == "init"]
    started, model = bool(inits), str(inits[0].get("model", "")) if inits else ""
    for event in reversed(events):
        if event.get("type") == "result":
            cost = event.get("total_cost_usd")
            error = event.get("subtype", "error") if event.get("is_error") else ""
            known = cost if isinstance(cost, int | float) else None
            return Ended(started, known, error, model)
    return Ended(started, None, "it gave no result", model)


def interrupted(case: str, cost: float | None, limit: float, model: str) -> Outcome:
    """Give the outcome of a run that was interrupted once its program had started.

    When the program printed no cost, it is the run's limit, which is never less
    than was spent.
    """
    known = limit if cost is None else cost
    return Outcome(case, Result.FAILED, known, "interrupted", model)


def finished(case: str, how: Ended, limit: float, why: str = "") -> Outcome:
    """Give the outcome of a run whose program ran: failed for `why`, else passed.

    When the program printed no cost, it is the run's limit, which is never less
    than was spent.
    """
    cost = limit if how.cost is None else how.cost
    verdict = Result.FAILED if why else Result.PASSED
    return Outcome(case, verdict, cost, why, how.model)


def cut_short(
    case: str, status: int | None, stopped: str, lines: Sequence[str], limit: float
) -> Outcome | None:
    """Give the outcome of a run that ends it unjudged; None to judge its files.

    One whose program did not run is refused. One that was stopped, or did not
    say how it was set up, failed.
    """
    if status is None:
        return Outcome(case, Result.REFUSED, 0.0, stopped)
    how = ended(lines)
    if stopped:
        return finished(case, how, limit, stopped)
    if not how.started:
        why = f"the run did not start: {' '.join(lines)[-TAIL:]}"
        return finished(case, how, limit, why)
    return None


def added(before: Mapping[str, str], after: Mapping[str, str]) -> tuple[str, ...]:
    """Give the files a run added: the ones git may be told to ignore."""
    return tuple(path for path in after if path not in before)


def changed_files(
    before: Mapping[str, str], after: Mapping[str, str], ignored: Collection[str]
) -> tuple[str, ...]:
    """Give the files a run added, removed or changed, without the ignored ones."""
    return tuple(
        path
        for path in sorted({*before, *after} - set(ignored))
        if before.get(path) != after.get(path)
    )


def disallowed(changed: Sequence[str], may_change: Sequence[str]) -> str:
    """Say why the files a run changed fail its case, or nothing."""
    out = outside(changed, may_change)
    if not out:
        return ""
    return f"it changed {', '.join(out)}, which the case does not allow"


def with_error(why: str, error: str) -> str:
    """Add to why a run's checks failed how the run itself ended, if badly."""
    return f"{why}; {error}" if error else why


def outside(changed: Sequence[str], may_change: Sequence[str]) -> tuple[str, ...]:
    """Give the changed files no entry of `may_change` covers.

    An entry covers a file by spelling it, matching it or being a folder above it.
    """
    return tuple(
        path
        for path in sorted(changed)
        if not any(
            path == pattern
            or fnmatchcase(path, pattern)
            or (pattern.endswith("/") and path.startswith(pattern))
            for pattern in may_change
        )
    )


@dataclass(frozen=True)
class Checked:
    """How one check line of a case went.

    `stopped` says why it was stopped or could not be started, and is empty when
    it ended by itself. `tail` is the end of what it printed.
    """

    line: str
    status: int | None
    stopped: str
    tail: str


def check_failure(check: Checked) -> str:
    """Say why a check line failed a run, or nothing when it passed."""
    if not check.stopped and check.status == 0:
        return ""
    why = check.stopped or f"exited {check.status}"
    return f"`{check.line}` {why}: {check.tail}"


def untouched_refusal(checked: Sequence[Checked]) -> str:
    """Say why the checks on the untouched copy refuse a case, or nothing.

    A check that did not finish refuses it, and so do checks that all pass. No
    other exit status does, 127 included: the run may be meant to create what a
    check calls.
    """
    for check in checked:
        if check.stopped:
            why = f"`{check.line}` on the untouched copy: {check.stopped}"
            return f"{why}: {check.tail}" if check.tail else why
    if all(check.status == 0 for check in checked):
        return "the checks already pass on the untouched copy"
    return ""


def _judged(name: str, copy: str) -> bool:
    """Say whether a program's name is one to look up before the checks run."""
    if name.startswith("-") or _NOT_A_NAME & set(name):
        return False
    if "/" not in name:
        return True
    # A path in the copy may be of a file the run is meant to create.
    return posixpath.isabs(name) and not PurePosixPath(
        posixpath.normpath(name)
    ).is_relative_to(copy)


def program_names(checks: Sequence[str], copy: str) -> tuple[tuple[str, str], ...]:
    """Give each program name to look up, with the check line that names it.

    `copy` is the path of the untouched copy.
    """
    return tuple(
        (name, line)
        for line in checks
        for name in shell.programs(line)
        if _judged(name, copy)
    )


def missing_refusal(named: Sequence[tuple[str, str]], found: Collection[str]) -> str:
    """Say why a program that is not there refuses a case, or nothing."""
    for name, line in named:
        if name not in found:
            return f"`{line}` names `{name}`, and there is no such program"
    return ""


def installed_plugin(text: str | None) -> str | None:
    """Give the folder of the installed `asdlc` plugin, from Claude Code's record."""
    try:
        plugins = json.loads(text or "")["plugins"]
        for key, installs in plugins.items():
            if key.partition("@")[0] == "asdlc":
                folder: str = installs[0]["installPath"]
                return folder
    except ValueError, KeyError, TypeError, IndexError, AttributeError:
        return None
    return None


def incomplete_copy(
    connected: bool,
    source: tuple[str | None, str | None],
    copy: tuple[str | None, str | None],
) -> str:
    """Say why a copy lacks part of the history it was copied from; empty if not.

    `connected` is whether `git fsck` found every object in the copy. Each history
    is what `git rev-parse HEAD` and `git for-each-ref` printed there, None for a
    command that failed.
    """

    def refused(why: str) -> str:
        return f"a copy of the repository lacks part of its history: {why}"

    if not connected:
        return refused("git fsck failed in it")
    commands = ("git rev-parse HEAD", "git for-each-ref")
    for command, there, here in zip(commands, source, copy, strict=True):
        if here is None:
            return refused(f"{command} failed in it")
        if here != there:
            return refused(f"{command} printed something else there")
    return ""


class Result(StrEnum):
    """How a run of a case can come out."""

    PASSED = "passed"
    FAILED = "failed"
    REFUSED = "refused"
    NOT_RUN = "not run"


@dataclass(frozen=True)
class Outcome:
    """How one run of a case came out."""

    case: str
    verdict: Result
    cost: float = 0.0
    why: str = ""
    model: str = ""

    def __post_init__(self) -> None:
        """Take the verdict's word for its `Result`, and refuse any other word."""
        object.__setattr__(self, "verdict", Result(self.verdict))


def rate(outcomes: Sequence[Outcome], asked: int) -> float:
    """Give the share of the runs asked for that passed: one not run did not."""
    passed = sum(outcome.verdict is Result.PASSED for outcome in outcomes)
    return passed / asked if asked else 0.0


@dataclass(frozen=True)
class Run:
    """One run of a case as the record holds it.

    `suite` is when the `eval start` it was part of began, to a fraction of a
    second so that two are told apart, and `asked` how many runs that was to
    make. Both times are seconds.
    """

    suite: float
    asked: int
    at: int
    case: str
    verdict: str
    cost: float
    why: str
    model: str
    plugin: str  # the plugin's version


def _typed(run: Run) -> bool:
    """Say whether each field of a run holds what it should; a file can be edited."""
    number = (int, float)
    return (
        all(isinstance(v, number) for v in (run.suite, run.at, run.cost))
        and isinstance(run.asked, int)
        and all(
            isinstance(v, str)
            for v in (run.case, run.verdict, run.why, run.model, run.plugin)
        )
    )


def recorded(run: Run) -> str:
    """Give a run's line in the record."""
    return json.dumps(asdict(run))


def runs(text: str | None) -> tuple[tuple[Run, ...], int]:
    """Read the record; give its runs, and how many lines were not one."""
    found, broken = [], 0
    for line in (text or "").splitlines():
        try:
            held = json.loads(line)
            run = Run(**held)
        except ValueError, TypeError:
            broken += 1
            continue
        if not _typed(run):
            broken += 1
            continue
        found.append(run)
    return tuple(found), broken


@dataclass(frozen=True)
class Suite:
    """What one `eval start` came to."""

    at: float
    passed: int
    asked: int
    cost: float
    models: tuple[str, ...]
    plugins: tuple[str, ...]

    @property
    def rate(self) -> float:
        return self.passed / self.asked if self.asked else 0.0


def suites(held: Sequence[Run]) -> tuple[Suite, ...]:
    """Give the record one `eval start` at a time, oldest first."""
    grouped: dict[float, list[Run]] = {}
    for run in held:
        grouped.setdefault(run.suite, []).append(run)
    return tuple(
        Suite(
            at,
            sum(run.verdict == Result.PASSED for run in found),
            found[0].asked,
            sum(run.cost for run in found),
            tuple(sorted({run.model for run in found if run.model})),
            tuple(sorted({run.plugin for run in found if run.plugin})),
        )
        for at, found in sorted(grouped.items())
    )


def counted(held: Sequence[Run]) -> tuple[Run, ...]:
    """Give each run a suite was asked for, oldest suite first.

    One asked for that has no line is given as not run, whatever the reason, so
    that it counts as not passed. It is never written to the record.
    """
    grouped: dict[float, list[Run]] = {}
    for run in held:
        grouped.setdefault(run.suite, []).append(run)
    every: list[Run] = []
    for suite, found in sorted(grouped.items()):
        asked, at = found[0].asked, found[-1].at
        unrecorded = Run(
            suite, asked, at, "not recorded", Result.NOT_RUN, 0, "", "", ""
        )
        every += [*found, *[unrecorded] * (asked - len(found))]
    return tuple(every)


def current(held: Sequence[Run]) -> tuple[Run, ...]:
    """Give the runs that say how the agent does now, oldest suite first.

    They are each case's runs in the latest suite that holds a line of it, and
    the runs such a suite was asked for and has no line for. A suite is later
    than another when it began later.
    """
    latest: dict[str, float] = {}
    for run in held:
        latest[run.case] = max(run.suite, latest.get(run.case, run.suite))
    suites_kept = set(latest.values())
    # A run with no line has a case no line names, so only its suite decides.
    return tuple(
        run
        for run in counted(held)
        if run.suite in suites_kept and latest.get(run.case, run.suite) == run.suite
    )


def plugin_version(folder: str, commit: str) -> str:
    """Give what a run records of its plugin: the commit, else the folder's name."""
    return commit or folder
