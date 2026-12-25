"""The course's indicators, and the ones worked out from the commits on main.

The indicators are those each lesson of Anthropic's AI-native SDLC playbook names
under "How you measure whether it worked". Nothing here judges a change: a value
comes from times, branch names and the files each commit changed.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from statistics import median

LEADING, LAGGING = "leading", "lagging"
_START = "Start intent "
_LATER = "not computed yet"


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


@dataclass(frozen=True)
class Measure:
    """An indicator's value, and what it was worked out from.

    `basis` is one `(what, number)` for each change behind the value. `value` is
    None when there is no number, and `note` then says why.
    """

    indicator: Indicator
    value: float | None = None
    unit: Unit = Unit.CHANGES
    basis: tuple[tuple[str, float], ...] = ()
    note: str = ""


_TELEMETRY = "needs telemetry"
_INCIDENTS = "needs an incident tracker"
_DEPLOYMENT = "needs a deployment"
_NO_POLICY = "no policy skills"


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


def _durations(
    indicator: Indicator, basis: list[tuple[str, float]], none: str
) -> Measure:
    if not basis:
        return Measure(indicator, unit=Unit.SECONDS, note=none)
    middle = median(number for _, number in basis)
    return Measure(indicator, middle, Unit.SECONDS, tuple(basis), "median")


def _time_to_intent(indicator: Indicator, history: Sequence[Commit]) -> Measure:
    started: dict[str, int] = {}
    for c in history:
        if c.subject.startswith(_START):
            slug = c.subject.removeprefix(_START)
            started[slug] = min(c.when, started.get(slug, c.when))
    written = _touched(history, "intent.md")
    basis = [
        (slug, written[slug][0] - when)
        for slug, when in started.items()
        if slug in written
    ]
    return _durations(indicator, basis, "no intent with a recorded start")


def _between(indicator: Indicator, history, first: str, then: str) -> Measure:
    one, other = _touched(history, first), _touched(history, then)
    basis = [
        (slug, times[0] - one[slug][0]) for slug, times in other.items() if slug in one
    ]
    return _durations(indicator, basis, f"no intent with both {first} and {then}")


def _changes_after(
    indicator: Indicator, history: Sequence[Commit], name: str, after: str
) -> Measure:
    """Count the commits of one document made after another first appeared."""
    changed, later = _touched(history, name), _touched(history, after)
    basis = [
        (slug, sum(when > later[slug][0] for when in changed.get(slug, ())))
        for slug in later
    ]
    if not basis:
        return Measure(indicator, note=f"no intent with a {after}")
    total = sum(number for _, number in basis)
    return Measure(indicator, total, Unit.CHANGES, tuple(basis), "in all")


def measures(history: Sequence[Commit]) -> tuple[Measure, ...]:
    """Give one measure for each indicator, from main's commits oldest first."""
    from_commits = {
        "time-to-intent": lambda i: _time_to_intent(i, history),
        "intent-churn": lambda i: _changes_after(i, history, "intent.md", "spec.md"),
        "intent-to-spec": lambda i: _between(i, history, "intent.md", "spec.md"),
        "spec-rework": lambda i: _changes_after(i, history, "spec.md", "plan.md"),
    }
    return tuple(
        Measure(i, note=i.why_none)
        if i.why_none
        else from_commits[i.name](i)
        if i.name in from_commits
        else Measure(i, note=_LATER)
        for i in INDICATORS
    )
