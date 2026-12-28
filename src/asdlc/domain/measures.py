"""The course's indicators, and the ones worked out from the commits on main.

The indicators are those each lesson of Anthropic's AI-native SDLC playbook names
under "How you measure whether it worked". Nothing here judges a change: a value
comes from times, branch names, the files each commit changed, and what GitHub
keeps about a pull request.
"""

from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass, replace
from enum import StrEnum
from statistics import median
from typing import assert_never

from asdlc.domain.documents import FILES, Document, Kind, bullets
from asdlc.domain.tasks import State, Task

LEADING, LAGGING = "leading", "lagging"
_START = "Start intent "
_LATER = "not computed yet"
_NO_ANSWER = "GitHub did not answer"
_NO_REMOTE = "there is no GitHub remote named origin"
# What gh 2.102.0 prints when no remote of the repository is on a host it knows.
_NO_HOST = (
    "none of the git remotes configured for this repository point to a known "
    "GitHub host"
)
SHALLOW = "the clone is shallow"
# The indicators worked out from commits a shallow clone may not hold.
_NEEDS_HISTORY = frozenset(
    {
        "time-to-intent",
        "intent-churn",
        "intent-to-spec",
        "spec-rework",
        "diff-matches-plan",
        "repeated-mistakes",
    }
)
_WEEK = 7 * 86400
_BUILD = ("task", "change")
_GATES = ("intent", "spec", "plan", "tasks", "build", "close")
_PASSED = frozenset({"success", "neutral", "skipped"})


class Unit(StrEnum):
    SECONDS = "seconds"
    CHANGES = "changes"
    SHARE = "share"


@dataclass(frozen=True)
class Commit:
    """A commit on main that is not a merge, and the files it added or changed."""

    id: str
    when: int
    subject: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class Event:
    """One thing on a pull request's timeline.

    `kind` is GitHub's name for it, such as `committed`, `reviewed` or
    `ready_for_review`. A commit has its id, `merge` says it has two parents,
    and `parents` holds their ids.
    """

    kind: str
    when: int
    who: str = ""
    sha: str = ""
    merge: bool = False
    parents: tuple[str, ...] = ()


@dataclass(frozen=True)
class PullRequest:
    """A pull request that was closed, merged or not, and what it changed."""

    number: int
    branch: str
    author: str
    opened: int
    merged: int | None
    draft: bool
    events: tuple[Event, ...]
    # What its merge changed on main; None when that merge is not in the clone.
    files: tuple[str, ...] | None = ()
    # The branch it was merged into, the last commit of its own branch, and the
    # commit GitHub gives for its merge.
    base: str = "main"
    head: str = ""
    merge: str = ""


# Each check run on a commit, as `(name, conclusion, when it started, its check
# suite's id)`; the conclusion is empty while it runs.
type Checks = tuple[tuple[str, str, int, int], ...]


@dataclass(frozen=True)
class Indicator:
    """One measure the course names.

    `why_none` says what is missing when there is no number to be had here, and
    `stand_in` what is counted in place of what the course names.
    """

    name: str
    stage: str
    kind: str
    title: str
    why_none: str = ""
    stand_in: str = ""


class How(StrEnum):
    """How a value is worked out from its changes."""

    MEDIAN = "median"
    MEAN = "mean"
    SHARE = "share"
    TOTAL = "in all"
    COUNT = "count"
    PER_WEEK = "per week"


@dataclass(frozen=True)
class Change:
    """One change behind a value: what it is, its number, and when it ended.

    `group` is its kind, where an indicator is asked for by kind.
    """

    what: str
    number: float
    when: int
    group: str = ""


@dataclass(frozen=True)
class Measure:
    """An indicator and the changes its value is worked out from.

    `missing` says why there is no number, and is empty when there is one.
    """

    indicator: Indicator
    how: How = How.TOTAL
    unit: Unit = Unit.CHANGES
    basis: tuple[Change, ...] = ()
    missing: str = ""
    # Every change to show, where that is more than those behind the value.
    every: tuple[Change, ...] = ()
    # The period asked about, in Unix seconds; no start when no date was given.
    start: int | None = None
    end: int = 0

    @property
    def value(self) -> float | None:
        if self.missing:
            return None
        return _worked(self.how, self.basis, self.start, self.end)

    @property
    def note(self) -> str:
        if self.missing:
            return self.missing
        return "" if self.how in (How.SHARE, How.COUNT) else self.how.value

    @property
    def shown(self) -> tuple[Change, ...]:
        """Give the changes to list for this value."""
        return self.every or self.basis

    @property
    def parts(self) -> tuple[tuple[str, float], ...]:
        """Give the value again for each group of changes, in the order first met."""
        groups: dict[str, list[Change]] = {}
        for change in self.basis:
            if change.group:
                groups.setdefault(change.group, []).append(change)
        return tuple(
            (name, _worked(self.how, changes, self.start, self.end))
            for name, changes in sorted(groups.items(), key=lambda g: _order(g[0]))
        )


def _order(group: str) -> int:
    return _GATES.index(group) if group in _GATES else len(_GATES)


def _worked(how: How, basis: Sequence[Change], start: int | None, end: int) -> float:
    numbers = [change.number for change in basis]
    match how:
        case How.MEDIAN:
            return median(numbers)
        case How.MEAN | How.SHARE:
            return sum(numbers) / len(numbers)
        case How.TOTAL:
            return sum(numbers)
        case How.COUNT:
            return len(numbers)
        case How.PER_WEEK:
            if not basis:
                return 0
            if start is None:
                times = [change.when for change in basis]
                taken = max(times) - min(times)
            else:
                taken = end - start
            return len(basis) / max(taken / _WEEK, 1)
        case _:
            assert_never(how)


def _from(
    indicator: Indicator,
    how: How,
    unit: Unit,
    changes: Sequence[Change],
    none: str,
) -> Measure:
    missing = "" if changes else none
    return Measure(indicator, how, unit, tuple(changes), missing)


def since(measure: Measure, when: int) -> Measure:
    """Keep the changes that ended at or after a time, and nothing else.

    A count of none is still a number; anything else with no change left has none.
    """
    if measure.missing:
        return measure
    kept = tuple(change for change in measure.basis if change.when >= when)
    none = "" if kept or measure.how is How.COUNT else "no change since then"
    every = tuple(change for change in measure.every if change.when >= when)
    return replace(measure, basis=kept, missing=none, start=when, every=every)


_TELEMETRY = "needs telemetry"
_INCIDENTS = "needs an incident tracker"
_DEPLOYMENT = "needs a deployment"
_NO_POLICY = "policy skills are not measured yet"


def _row(
    name: str, stage: str, kind: str, title: str, why: str = "", stand_in: str = ""
) -> Indicator:
    return Indicator(name, stage, kind, title, why, stand_in)


INDICATORS = (
    _row("time-to-intent", "plan", LEADING, "Time to a committed intent"),
    _row("intent-survival", "plan", LAGGING, "Survival rate"),
    _row("intent-churn", "plan", LAGGING, "Changes to an intent after its spec"),
    _row("intent-to-spec", "design", LEADING, "Intent commit to spec commit"),
    _row("spec-rework", "design", LAGGING, "Spec commits after the first plan"),
    _row("first-pass-merges", "build", LEADING, "Share merged from the first pass"),
    _row("plan-to-merge", "build", LEADING, "Plan approval to merged pull request"),
    _row("rework-cycles", "build", LAGGING, "Rework cycles per change"),
    _row("diff-matches-plan", "build", LAGGING, "Merged diff still matches the plan"),
    _row(
        "repeated-mistakes",
        "build",
        LEADING,
        "Repeated mistakes CLAUDE.md should have caught",
        stand_in="changes to CLAUDE.md",
    ),
    _row("time-to-first-merge", "build", LAGGING, "A new member's first merge"),
    _row("policy-to-skill", "build", LEADING, "Policy change to skill", _NO_POLICY),
    _row("policy-findings", "build", LAGGING, "Findings citing policy", _NO_POLICY),
    _row("concurrent-sessions", "build", LEADING, "Concurrent sessions", _TELEMETRY),
    _row("time-steering", "build", LEADING, "Share of the day steering", _TELEMETRY),
    _row("merged-per-week", "build", LAGGING, "Changes merged per week"),
    _row("first-pass-ci", "test", LEADING, "First-pass CI success"),
    _row("review-time", "test", LAGGING, "Review time per pull request"),
    _row("change-failure-rate", "test", LAGGING, "Change failure rate", _INCIDENTS),
    _row("eval-pass-rate", "test", LEADING, "Eval pass rate over time"),
    _row("incident-to-eval", "test", LEADING, "Incident to eval", _INCIDENTS),
    _row("ci-regressions", "test", LAGGING, "Regressions caught in CI", _INCIDENTS),
    _row("first-review", "deploy", LEADING, "Time to first review"),
    _row(
        "comments-resolved",
        "deploy",
        LEADING,
        "Review comments resolved without a person",
        "one account writes and reviews, so they cannot be told apart",
    ),
    _row("escaped-defects", "deploy", LAGGING, "Defects caught or escaped", _INCIDENTS),
    _row(
        "gate-waiting",
        "deploy",
        LEADING,
        "Time waiting on each approval gate",
        stand_in="ready to merged, per kind of branch",
    ),
    _row("gate-violations", "deploy", LAGGING, "Gate violations", _INCIDENTS),
    _row("pipeline-triage", "deploy", LEADING, "Failures triaged", _DEPLOYMENT),
    _row("dora", "deploy", LAGGING, "DORA measures", _DEPLOYMENT),
    _row("breach-to-intent", "maintain", LEADING, "Breach to intent", _DEPLOYMENT),
    _row("findings-fixed", "maintain", LAGGING, "Findings that merge", _DEPLOYMENT),
    _row("repeat-incidents", "maintain", LAGGING, "Repeat incidents", _INCIDENTS),
)


def _slug(path: str, name: str) -> str:
    """Give the intent whose `intent/<slug>/<name>` a path is; empty when not one."""
    parts = path.split("/")
    return parts[1] if len(parts) == 3 and parts[::2] == ["intent", name] else ""


def _touched(history: Sequence[Commit], name: str) -> dict[str, list[int]]:
    """Give, for each intent, when one document was committed, earliest first.

    Commits are compared by their dates: between branches that were open at the
    same time, the order git lists them in says nothing about which came first.
    """
    found: dict[str, list[int]] = {}
    for commit in history:
        for path in commit.files:
            if slug := _slug(path, name):
                found.setdefault(slug, []).append(commit.when)
    return {slug: sorted(times) for slug, times in found.items()}


def _durations(indicator: Indicator, basis: list[Change], none: str) -> Measure:
    return _from(indicator, How.MEDIAN, Unit.SECONDS, basis, none)


def _time_to_intent(indicator: Indicator, history: Sequence[Commit]) -> Measure:
    started: dict[str, int] = {}
    for c in history:
        if c.subject.startswith(_START):
            slug = c.subject.removeprefix(_START)
            started[slug] = min(c.when, started.get(slug, c.when))
    written = _touched(history, "intent.md")
    basis = [
        Change(slug, written[slug][0] - when, written[slug][0])
        for slug, when in started.items()
        if slug in written
    ]
    return _durations(indicator, basis, "no intent with a recorded start")


def _between(
    indicator: Indicator, history: Sequence[Commit], first: str, then: str
) -> Measure:
    one, other = _touched(history, first), _touched(history, then)
    basis = [
        Change(slug, times[0] - one[slug][0], times[0])
        for slug, times in other.items()
        if slug in one
    ]
    return _durations(indicator, basis, f"no intent with both {first} and {then}")


def _changes_after(
    indicator: Indicator, history: Sequence[Commit], name: str, after: str
) -> Measure:
    """Count the commits of one document made after another first appeared."""
    changed, later = _touched(history, name), _touched(history, after)
    basis = [
        Change(slug, sum(w > first for w in changed.get(slug, ())), first)
        for slug, (first, *_) in later.items()
    ]
    return _from(indicator, How.TOTAL, Unit.CHANGES, basis, f"no intent with a {after}")


def _kind(branch: str) -> str:
    """Give the group a branch belongs to; empty for one asdlc does not name."""
    first = branch.partition("/")[0]
    if first in _BUILD:
        return "build"
    # A branch merely called `build/...` is not a build of a task or a change.
    return "" if first == "build" else first


def _slug_of(branch: str) -> str:
    return branch.split("/")[1] if "/" in branch else ""


def _ready(pull: PullRequest) -> int | None:
    """Give when a pull request was first ready for review; None when never.

    One with no `ready_for_review` on its timeline was ready from its opening,
    unless it is still a draft.
    """
    marked = [e.when for e in pull.events if e.kind == "ready_for_review"]
    if marked:
        return min(marked)
    return None if pull.draft else pull.opened


def _ancestors(sha: str, parents: Mapping[str, tuple[str, ...]]) -> set[str]:
    """Give every commit that one builds on, as far as `parents` goes."""
    found: set[str] = set()
    waiting = list(parents.get(sha, ()))
    while waiting:
        parent = waiting.pop()
        if parent not in found:
            found.add(parent)
            waiting.extend(parents.get(parent, ()))
    return found


def first_ready_commit(pull: PullRequest) -> str:
    """Give the commit a build's checks judged first; empty when there is none.

    Of commits made in the same second, it is the one the others do not build
    on, and the last on the timeline where none builds on another.
    """
    ready = _ready(pull)
    if ready is None or _kind(pull.branch) != "build":
        return ""
    made = [e for e in pull.events if e.kind == "committed" and e.when <= ready]
    if not made:
        return ""
    latest = max(e.when for e in made)
    tied = [e.sha for e in made if e.when == latest]
    parents = {e.sha: e.parents for e in pull.events if e.kind == "committed"}
    built_on = set().union(*(_ancestors(sha, parents) for sha in tied))
    return [sha for sha in tied if sha not in built_on][-1]


def _rework(pull: PullRequest) -> int:
    """Count the times a ready pull request was followed by further commits.

    Commits pushed one after another are one time, until it is marked ready or
    reviewed again. A merge of main into the branch is not further work.
    """
    ready = _ready(pull)
    if ready is None:
        return 0
    cycles, waiting = 0, True
    for event in sorted(pull.events, key=lambda e: e.when):
        if event.when <= ready:
            continue
        if event.kind in ("ready_for_review", "reviewed"):
            waiting = True
        elif event.kind == "committed" and not event.merge and waiting:
            cycles, waiting = cycles + 1, False
    return cycles


def _share(indicator: Indicator, basis: list[Change], none: str) -> Measure:
    return _from(indicator, How.SHARE, Unit.SHARE, basis, none)


def _named(pull: PullRequest) -> str:
    return f"#{pull.number} {pull.branch}"


def _ended(pull: PullRequest) -> int:
    """Give when a pull request's change ended: its merge, or else its opening."""
    return pull.opened if pull.merged is None else pull.merged


def _of(pull: PullRequest, number: float, group: str = "") -> Change:
    return Change(_named(pull), number, _ended(pull), group)


def _merged_builds(pulls: Sequence[PullRequest]) -> list[PullRequest]:
    return [p for p in pulls if p.merged is not None and _kind(p.branch) == "build"]


def _survival(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    survived: dict[str, Change] = {}
    for pull in pulls:
        if _kind(pull.branch) == "intent":
            slug = _slug_of(pull.branch)
            kept = survived.get(slug)
            survived[slug] = Change(
                slug,
                float(pull.merged is not None or bool(kept and kept.number)),
                max(_ended(pull), kept.when if kept else 0),
            )
    basis = [survived[slug] for slug in sorted(survived)]
    return _share(indicator, basis, "no intent's pull request is closed")


def _first_pass(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = [
        _of(p, float(not _rework(p)))
        for p in _merged_builds(pulls)
        if _ready(p) is not None
    ]
    return _share(indicator, basis, "no build has merged")


def _plan_to_merge(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    accepted: dict[str, int] = {}
    for p in pulls:
        if p.merged is not None and _kind(p.branch) == "plan":
            slug = _slug_of(p.branch)
            accepted[slug] = min(p.merged, accepted.get(slug, p.merged))
    basis = [
        _of(p, p.merged - accepted[_slug_of(p.branch)])
        for p in _merged_builds(pulls)
        if p.merged is not None and _slug_of(p.branch) in accepted
    ]
    return _durations(indicator, basis, "no build merged after a plan's pull request")


def _rework_cycles(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = [_of(p, _rework(p)) for p in _merged_builds(pulls)]
    return _from(indicator, How.MEAN, Unit.CHANGES, basis, "no build has merged")


def planned(
    documents: Sequence[Document], found: Sequence[Task]
) -> dict[str, tuple[str, ...]]:
    """Give the files each plan lists, for the intents with every task done."""
    states: dict[str, set[State]] = {}
    for task in found:
        states.setdefault(task.slug, set()).add(task.state)
    return {
        d.slug: tuple(map(planned_path, bullets(d.sections.get(FILES, ()))))
        for d in documents
        if d.kind is Kind.PLAN and d.task is None and states.get(d.slug) == {State.DONE}
    }


def planned_path(entry: str) -> str:
    """Give the path a plan's file list entry names, without a note such as `(new)`."""
    return entry.partition(" (")[0].strip()


def _listed(path: str, entries: Sequence[str]) -> bool:
    return any(path == e or (e.endswith("/") and path.startswith(e)) for e in entries)


def _matches_plan(
    indicator: Indicator,
    pulls: Sequence[PullRequest],
    planned: Mapping[str, Sequence[str]],
) -> Measure:
    basis = []
    for slug, entries in sorted(planned.items()):
        builds = [p for p in _merged_builds(pulls) if _slug_of(p.branch) == slug]
        # Without every merge's files, a match or a miss would be a guess.
        if any(p.files is None for p in builds):
            continue
        changed = {
            path
            for p in builds
            for path in p.files or ()
            if not path.startswith("intent/")
        }
        if not changed:
            continue
        same = all(_listed(path, entries) for path in changed) and all(
            any(_listed(path, [entry]) for path in changed) for entry in entries
        )
        basis.append(Change(slug, float(same), max(map(_ended, builds))))
    return _share(indicator, basis, "no intent has every task done")


def _claude_changes(indicator: Indicator, history: Sequence[Commit]) -> Measure:
    basis = tuple(
        Change(c.id[:7], 1, c.when) for c in history if "CLAUDE.md" in c.files
    )
    missing = "" if history else "no commits"
    return Measure(indicator, How.COUNT, Unit.CHANGES, basis, missing)


def _first_merge(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    opened: dict[str, int] = {}
    merged: dict[str, int] = {}
    for p in pulls:
        opened[p.author] = min(p.opened, opened.get(p.author, p.opened))
        if p.merged is not None:
            merged[p.author] = min(p.merged, merged.get(p.author, p.merged))
    basis = [
        Change(who, when - opened[who], when) for who, when in sorted(merged.items())
    ]
    return _durations(indicator, basis, "nothing has merged")


def _per_week(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = [_of(p, 1) for p in pulls if p.merged is not None]
    return _from(indicator, How.PER_WEEK, Unit.CHANGES, basis, "nothing has merged")


def _first_ci(
    indicator: Indicator,
    pulls: Sequence[PullRequest],
    checks: Mapping[str, Checks | None],
) -> Measure:
    basis = []
    for pull in pulls:
        sha = first_ready_commit(pull)
        if not sha:
            continue
        runs = checks.get(sha)
        if runs is None:
            return Measure(indicator, How.SHARE, Unit.SHARE, missing=_NO_ANSWER)
        # A re-run stays in its check suite; a namesake elsewhere has its own.
        first: dict[tuple[int, str], tuple[int, str]] = {}
        for name, conclusion, started, suite in runs:
            key = suite, name
            if key not in first or started < first[key][0]:
                first[key] = started, conclusion
        conclusions = [conclusion for _, conclusion in first.values()]
        if conclusions and all(conclusions):
            passed = all(c in _PASSED for c in conclusions)
            basis.append(_of(pull, float(passed)))
    return _share(indicator, basis, "no build has finished checks")


def _waits(pulls: Sequence[PullRequest]) -> list[tuple[PullRequest, int]]:
    """Give each merged pull request with how long it was ready before merging."""
    found = []
    for pull in pulls:
        ready = _ready(pull)
        if pull.merged is not None and ready is not None:
            found.append((pull, pull.merged - ready))
    return found


def _review_time(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = [_of(p, took) for p, took in _waits(_merged_builds(pulls))]
    return _durations(indicator, basis, "no build has merged")


def _first_review(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = []
    for pull in pulls:
        ready = _ready(pull)
        others = [
            e.when for e in pull.events if e.kind == "reviewed" and e.who != pull.author
        ]
        if ready is not None and others:
            basis.append(_of(pull, max(min(others) - ready, 0)))
    none = "no pull request was reviewed by someone other than its author"
    return _durations(indicator, basis, none)


def _gate_waiting(indicator: Indicator, pulls: Sequence[PullRequest]) -> Measure:
    basis = [
        _of(p, took, _kind(p.branch))
        for p, took in _waits(pulls)
        if _kind(p.branch) in _GATES
    ]
    return _durations(indicator, basis, "no pull request has merged")


def _reached_main(pulls: Sequence[PullRequest], held: Set[str]) -> list[PullRequest]:
    """Give each pull request, as not merged when its work never reached main.

    One merged into another branch reached main when `held`, the commits main
    holds, has the last commit of its branch or the commit of its merge.
    """
    return [
        p
        if p.merged is None or p.base == "main" or p.head in held or p.merge in held
        else replace(p, merged=None)
        for p in pulls
    ]


def why_unread(origin: bool, said: str) -> str:
    """Give why there are no pull requests to work a value out from.

    `origin` says whether the repository has a remote of that name, and `said`
    is what the program for GitHub printed when it failed.
    """
    return _NO_REMOTE if not origin or _NO_HOST in said else _NO_ANSWER


def measures(
    history: Sequence[Commit],
    pulls: Sequence[PullRequest] | None = None,
    checks: Mapping[str, Checks | None] | None = None,
    planned: Mapping[str, Sequence[str]] | None = None,
    evaluated: Sequence[Change] = (),
    end: int = 0,
    shallow: bool = False,
    held: Set[str] = frozenset(),
    unread: str = _NO_ANSWER,
    recorded: Sequence[Change] = (),
) -> tuple[Measure, ...]:
    """Give one measure for each indicator.

    `history` is main's commits, oldest first. `pulls` is the closed pull
    requests, None when they were not read, and then every value that needs them
    is missing, not zero, for the reason `unread` gives. `checks` holds the
    check runs of the commits `first_ready_commit` names. `planned` is, for each
    intent with every task done, the files its plan lists. `evaluated` is one
    change for each eval run the pass rate is over: 1 when it passed and 0 when
    not. `recorded` is the same for every run in the record, which is listed
    beside that value. `end` is the time the command is run, in Unix seconds,
    where the period that `since` starts comes to an end. `shallow` says the
    clone's history is cut off, and then every value that depends on it is
    missing. `held` is the id of every commit main holds: a pull request merged
    into another branch is merged only when main holds its work. In a shallow
    clone that holds too little to say so, and then every value that reads when
    a pull request was merged is missing as well.
    """
    reached = None if pulls is None else _reached_main(pulls, held)
    # A pull request left out of a shallow clone may have reached main after all.
    cut_off = shallow and pulls is not None and reached != list(pulls)
    from_commits: dict[str, Callable[[Indicator], Measure]] = {
        "time-to-intent": lambda i: _time_to_intent(i, history),
        "intent-churn": lambda i: _changes_after(i, history, "intent.md", "spec.md"),
        "intent-to-spec": lambda i: _between(i, history, "intent.md", "spec.md"),
        "spec-rework": lambda i: _changes_after(i, history, "spec.md", "plan.md"),
        "repeated-mistakes": lambda i: _claude_changes(i, history),
        "eval-pass-rate": lambda i: replace(
            _share(i, list(evaluated), "no eval run is recorded"),
            every=tuple(recorded),
        ),
    }
    from_pulls: dict[str, Callable[[Indicator, Sequence[PullRequest]], Measure]] = {
        "intent-survival": lambda i, seen: _survival(i, seen),
        "first-pass-merges": lambda i, seen: _first_pass(i, seen),
        "plan-to-merge": lambda i, seen: _plan_to_merge(i, seen),
        "rework-cycles": lambda i, seen: _rework_cycles(i, seen),
        "diff-matches-plan": lambda i, seen: _matches_plan(i, seen, planned or {}),
        "time-to-first-merge": lambda i, seen: _first_merge(i, seen),
        "merged-per-week": lambda i, seen: _per_week(i, seen),
        "first-pass-ci": lambda i, seen: _first_ci(i, seen, checks or {}),
        "review-time": lambda i, seen: _review_time(i, seen),
        "first-review": lambda i, seen: _first_review(i, seen),
        "gate-waiting": lambda i, seen: _gate_waiting(i, seen),
    }

    def one(i: Indicator) -> Measure:
        if i.why_none:
            return Measure(i, missing=i.why_none)
        if shallow and i.name in _NEEDS_HISTORY:
            return Measure(i, missing=SHALLOW)
        if i.name in from_commits:
            return from_commits[i.name](i)
        if i.name in from_pulls:
            if reached is None:
                return Measure(i, missing=unread)
            # Each of these dates its changes by when a pull request was merged.
            if cut_off:
                return Measure(i, missing=SHALLOW)
            return from_pulls[i.name](i, reached)
        return Measure(i, missing=_LATER)

    return tuple(replace(one(i), end=end) for i in INDICATORS)
