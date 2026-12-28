"""The measures worked out from commits."""

import pytest

from asdlc.domain.documents import parse
from asdlc.domain.measures import (
    INDICATORS,
    SHALLOW,
    Change,
    Commit,
    Event,
    Indicator,
    Measure,
    PullRequest,
    first_ready_commit,
    measures,
    planned,
    planned_path,
    since,
    why_unread,
)
from asdlc.domain.tasks import State, Task


def commit(when: int, *files: str, subject: str = "work") -> Commit:
    return Commit(f"c{when}", when, subject, files)


HISTORY = (
    commit(100, subject="Start intent claims"),
    commit(160, "intent/claims/intent.md"),
    commit(400, "intent/claims/spec.md"),
    commit(500, "intent/claims/intent.md"),
    commit(600, "intent/claims/plan.md"),
    commit(700, "intent/claims/spec.md", "intent/claims/plan.md"),
    commit(800, "intent/claims/tasks/01-x/plan.md"),
)


def found(history=HISTORY) -> dict:
    return {m.indicator.name: m for m in measures(history)}


@pytest.mark.parametrize(
    ("name", "value", "behind"),
    [
        ("time-to-intent", 60, 1),
        ("intent-to-spec", 240, 1),
        ("intent-churn", 1, 1),
        ("spec-rework", 1, 1),
    ],
)
def test_a_value_from_commits(name, value, behind):
    measure = found()[name]

    assert (measure.value, len(measure.basis)) == (value, behind)


def test_a_duration_is_the_median_over_intents():
    history = HISTORY + tuple(
        c
        for slug, wait in (("a", 10), ("b", 1000))
        for c in (
            commit(900, subject=f"Start intent {slug}"),
            commit(900 + wait, f"intent/{slug}/intent.md"),
        )
    )

    assert found(history)["time-to-intent"].value == 60


def test_every_indicator_has_one_measure_and_one_without_a_number_says_why():
    all_of = measures(())

    assert [m.indicator for m in all_of] == list(INDICATORS)
    assert all(m.value is None and m.note for m in all_of)
    assert found()["dora"].note == "needs a deployment"


@pytest.mark.parametrize("name", ["policy-to-skill", "policy-findings"])
def test_a_policy_indicator_has_no_number_and_says_it_is_not_measured(name):
    measure = found()[name]

    assert (measure.value, measure.note) == (None, "policy skills are not measured yet")


def test_indicator_names_are_distinct():
    assert len({i.name for i in INDICATORS}) == len(INDICATORS)


def test_commits_are_compared_by_date_not_by_the_order_they_are_listed_in():
    """A spec change made on a branch open beside the plan's is listed before it."""
    history = (
        commit(100, "intent/claims/spec.md"),
        commit(300, "intent/claims/spec.md"),
        commit(200, "intent/claims/plan.md"),
    )

    assert found(history)["spec-rework"].value == 1


def event(kind: str, when: int, **more) -> Event:
    return Event(kind, when, **more)


def made(
    when: int, sha: str = "", merge: bool = False, parents: tuple[str, ...] = ()
) -> Event:
    sha = sha or f"s{when}"
    return Event("committed", when, sha=sha, merge=merge, parents=parents)


def pull(
    number: int,
    branch: str,
    merged: int | None = 1000,
    events: tuple[Event, ...] = (),
    *,
    opened: int = 100,
    draft: bool = False,
    author: str = "ann",
    files: tuple[str, ...] = (),
    base: str = "main",
    head: str = "",
    merge: str = "",
) -> PullRequest:
    return PullRequest(
        number,
        branch,
        author,
        opened,
        merged,
        draft,
        events,
        files,
        base,
        head,
        merge,
    )


def asked(*pulls: PullRequest, checks=None, planned=None) -> dict:
    return {
        m.indicator.name: m
        for m in measures(HISTORY, list(pulls), checks or {}, planned or {})
    }


READY = event("ready_for_review", 400)


def test_without_an_answer_from_github_there_is_no_number_and_never_zero():
    measure = found()["rework-cycles"]

    assert (measure.value, measure.note) == (None, "GitHub did not answer")


def test_survival_is_the_share_of_intents_whose_pull_request_merged():
    of = asked(
        pull(1, "intent/a"),
        pull(2, "intent/b", merged=None),
        pull(3, "intent/c", merged=None),
        pull(4, "intent/c"),
    )

    assert of["intent-survival"].value == pytest.approx(2 / 3)


@pytest.mark.parametrize(
    ("later", "cycles"),
    [
        ((), 0),
        ((made(300),), 0),
        ((made(500), made(600)), 1),
        ((made(500), event("reviewed", 600), made(700)), 2),
        ((made(500, merge=True),), 0),
    ],
)
def test_rework_is_the_times_a_ready_pull_request_got_further_commits(later, cycles):
    of = asked(pull(1, "task/a/01-x", events=(made(200), READY, *later)))

    assert of["rework-cycles"].value == cycles
    assert of["first-pass-merges"].value == (cycles == 0)


def test_a_pull_request_never_marked_ready_was_ready_when_opened_unless_a_draft():
    of = asked(pull(1, "task/a/01-x"), pull(2, "change/b", draft=True))

    assert [(c.what, c.number) for c in of["review-time"].basis] == [
        ("#1 task/a/01-x", 900)
    ]


def test_a_plans_approval_is_timed_to_each_build_that_merged_after_it():
    of = asked(pull(1, "plan/a", merged=300), pull(2, "task/a/01-x", merged=1000))

    assert of["plan-to-merge"].value == 700


@pytest.mark.parametrize(
    ("changed", "listed", "same"),
    [
        (("src/a.py", "intent/a/plan.md"), ("src/a.py",), 1),
        (("src/a.py", "src/b.py"), ("src/a.py",), 0),
        (("src/a.py",), ("src/a.py", "README.md"), 0),
        (("cases/one.toml",), ("cases/",), 1),
    ],
)
def test_a_diff_matches_its_plan_when_the_two_name_the_same_files(
    changed, listed, same
):
    of = asked(pull(1, "task/a/01-x", files=changed), planned={"a": listed})

    assert of["diff-matches-plan"].value == same


def test_first_pass_ci_judges_the_commit_that_was_ready_by_each_checks_first_run():
    built = pull(1, "task/a/01-x", events=(made(200, "first"), READY, made(500)))
    checks = {"first": (("check", "success", 450, 1), ("check", "failure", 410, 1))}

    assert first_ready_commit(built) == "first"
    assert asked(built, checks=checks)["first-pass-ci"].value == 0


@pytest.mark.parametrize(("failed_at", "passed_at"), [(410, 450), (450, 410)])
def test_first_pass_ci_counts_a_failed_check_beside_its_namesake_in_another_suite(
    failed_at, passed_at
):
    built = pull(1, "task/a/01-x", events=(made(200, "first"), READY))
    runs = (("check", "success", passed_at, 1), ("check", "failure", failed_at, 2))

    assert asked(built, checks={"first": runs})["first-pass-ci"].value == 0


def test_first_pass_ci_keeps_a_passing_first_run_over_its_failing_rerun():
    built = pull(1, "task/a/01-x", events=(made(200, "first"), READY))
    runs = (("check", "failure", 450, 1), ("check", "success", 410, 1))

    assert asked(built, checks={"first": runs})["first-pass-ci"].value == 1


def head(*commits: Event) -> str:
    return first_ready_commit(pull(1, "task/a/01-x", events=(*commits, READY)))


@pytest.mark.parametrize("order", [1, -1])
def test_of_a_parent_and_child_made_in_one_second_the_child_is_judged(order):
    commits = (made(200, "one"), made(200, "two", parents=("one",)))

    assert head(*commits[::order]) == "two"


def test_tied_commits_are_joined_through_a_commit_made_earlier():
    commits = (
        made(200, "last", parents=("between",)),
        made(100, "between", parents=("first",)),
        made(200, "first"),
    )

    assert head(*commits) == "last"


def test_of_tied_commits_on_no_one_line_the_last_listed_is_judged():
    assert head(made(200, "one"), made(200, "two")) == "two"


def test_the_commit_made_latest_is_judged_wherever_it_is_listed():
    assert head(made(300, "late"), made(200, "early")) == "late"


def test_a_child_made_after_the_ready_time_is_not_judged():
    commits = (
        made(200, "one"),
        made(200, "two", parents=("one",)),
        made(500, "after", parents=("two",)),
    )

    assert head(*commits) == "two"


@pytest.mark.parametrize(
    ("runs", "value", "note"),
    [
        ((("check", "success", 1, 1),), 1, ""),
        ((("check", "", 1, 1),), None, "no build has finished checks"),
        (None, None, "GitHub did not answer"),
    ],
)
def test_checks_that_are_running_or_unread_give_no_number(runs, value, note):
    built = pull(1, "task/a/01-x", events=(made(200, "first"), READY))
    measure = asked(built, checks={"first": runs})["first-pass-ci"]

    assert (measure.value, measure.note) == (value, note)


def test_a_first_review_is_one_by_someone_else():
    reviews = (
        READY,
        event("reviewed", 450, who="ann"),
        event("reviewed", 700, who="b"),
    )
    of = asked(pull(1, "task/a/01-x", events=reviews))

    assert of["first-review"].value == 300


def test_gate_waiting_is_given_for_each_kind_of_branch():
    of = asked(pull(1, "spec/a", merged=200), pull(2, "change/b", merged=900))

    assert of["gate-waiting"].parts == (("spec", 100), ("build", 800))
    assert of["gate-waiting"].indicator.stand_in


def test_gate_waiting_counts_the_time_a_closing_waited():
    of = asked(pull(1, "close/a", merged=300))

    assert of["gate-waiting"].parts == (("close", 200),)
    assert [c.what for c in of["gate-waiting"].basis] == ["#1 close/a"]


def test_merged_per_week_and_a_new_authors_first_merge():
    week = 7 * 86400
    of = asked(
        pull(1, "task/a/01-x", merged=1000),
        pull(2, "fix/b", merged=1000 + 2 * week, author="bo", opened=600),
    )

    assert of["merged-per-week"].value == 1
    assert [c.what for c in of["time-to-first-merge"].basis] == ["ann", "bo"]


_DAY = 86400


def merged_per_week(*merged: int, date: int | None = None, end: int = 0):
    """Give changes merged per week for merges at these times."""
    pulls = [pull(n, f"task/a/0{n}-x", merged=when) for n, when in enumerate(merged)]
    of = {m.indicator.name: m for m in measures((), pulls, end=end)}
    measure = of["merged-per-week"]
    return measure if date is None else since(measure, date)


def test_with_a_date_merges_are_divided_by_the_weeks_from_it_to_the_end():
    measure = merged_per_week(8 * _DAY, 9 * _DAY, date=7 * _DAY, end=35 * _DAY)

    assert measure.value == 0.5


def test_a_date_less_than_a_week_before_the_end_gives_the_number_of_merges():
    merged = (8 * _DAY, 9 * _DAY, 9 * _DAY)

    assert merged_per_week(*merged, date=7 * _DAY, end=10 * _DAY).value == 3


def test_an_earlier_date_with_the_same_merges_gives_a_lower_value():
    merged = (30 * _DAY, 31 * _DAY)

    later = merged_per_week(*merged, date=21 * _DAY, end=35 * _DAY)
    earlier = merged_per_week(*merged, date=7 * _DAY, end=35 * _DAY)

    assert earlier.basis == later.basis
    assert earlier.value < later.value


@pytest.mark.parametrize("end", [0, 15 * _DAY, 700 * _DAY])
def test_without_a_date_the_value_is_the_same_whatever_the_end(end):
    assert merged_per_week(_DAY, 15 * _DAY, end=end).value == 1


@pytest.mark.parametrize("entry", ["a.py", "a.py (new)", "a.py (removed)"])
def test_a_note_after_a_path_in_a_plan_is_not_part_of_it(entry):
    assert planned_path(entry) == "a.py"


def test_since_keeps_later_changes_and_works_the_value_out_again():
    of = asked(
        pull(1, "spec/a", merged=200),
        pull(2, "task/a/01-x", merged=900),
        pull(3, "task/a/02-y", merged=1100),
    )

    later = since(of["gate-waiting"], 900)

    assert (later.value, len(later.basis)) == (900, 2)
    assert later.parts == (("build", 900),)


@pytest.mark.parametrize(
    ("name", "value"),
    [("review-time", None), ("repeated-mistakes", 0)],
)
def test_since_a_time_with_no_change_only_a_count_is_still_a_number(name, value):
    of = asked(pull(1, "task/a/01-x"))

    assert since(of[name], 10_000).value == value


def test_a_merge_the_clone_does_not_have_gives_no_match_or_miss():
    built = pull(1, "task/a/01-x", files=None)

    assert asked(built, planned={"a": ("x.py",)})["diff-matches-plan"].value is None


def test_a_branch_merely_called_build_is_not_a_build():
    of = asked(pull(1, "build/installer"), pull(2, "task/a/01-x"))

    assert [c.what for c in of["review-time"].basis] == ["#2 task/a/01-x"]
    assert [c.what for c in of["gate-waiting"].basis] == ["#2 task/a/01-x"]


NEEDS_HISTORY = {
    "time-to-intent",
    "intent-churn",
    "intent-to-spec",
    "spec-rework",
    "diff-matches-plan",
    "repeated-mistakes",
}


def shallow_and_whole(pulls) -> tuple[dict, dict]:
    """Give the measures of the same data in a shallow clone and in a full one."""
    return tuple(
        {
            m.indicator.name: m
            for m in measures(
                HISTORY + (commit(900, "CLAUDE.md"),),
                pulls,
                planned={"claims": ["app.py"]},
                evaluated=[Change("case", 1.0, 100)],
                end=1000,
                shallow=shallow,
            )
        }
        for shallow in (True, False)
    )


@pytest.mark.parametrize("pulls", [(), None], ids=["answered", "no answer"])
def test_a_shallow_clone_has_no_value_for_what_depends_on_the_history(pulls):
    shallow, _ = shallow_and_whole(pulls)

    for name in NEEDS_HISTORY:
        for measure in (shallow[name], since(shallow[name], 500)):
            assert (measure.value, measure.note, measure.basis) == (None, SHALLOW, ())


@pytest.mark.parametrize("pulls", [(), None], ids=["answered", "no answer"])
def test_a_shallow_clone_changes_no_other_indicator(pulls):
    shallow, whole = shallow_and_whole(pulls)

    others = set(whole) - NEEDS_HISTORY
    assert {n: shallow[n] for n in others} == {n: whole[n] for n in others}


# The indicators that read when a pull request was merged.
READS_MERGES = (
    "intent-survival",
    "first-pass-merges",
    "plan-to-merge",
    "rework-cycles",
    "diff-matches-plan",
    "time-to-first-merge",
    "merged-per-week",
    "first-pass-ci",
    "review-time",
    "first-review",
    "gate-waiting",
)


def stacked(base: str, merged: int | None = 1000) -> list[PullRequest]:
    """Give pull requests merged into `base` that every such indicator would count."""
    events = (made(300, "s1"), READY, event("reviewed", 500, who="bob"))
    on = {"base": base, "merged": merged}
    return [
        pull(1, "intent/claims", events=(READY,), head="h1", merge="m1", **on),
        pull(2, "plan/claims", events=(READY,), head="h2", merge="m2", **on),
        pull(
            3,
            "task/claims/01-x",
            events=events,
            files=("app.py",),
            head="h3",
            merge="m3",
            **on,
        ),
    ]


def counted(pulls, held=frozenset(), shallow: bool = False) -> dict:
    return {
        m.indicator.name: m
        for m in measures(
            HISTORY,
            pulls,
            {"s1": (("ci", "success", 310, 1),)},
            {"claims": ["app.py"]},
            end=2000,
            shallow=shallow,
            held=held,
        )
    }


def test_a_merge_main_does_not_hold_is_counted_by_no_measure():
    left_out = counted(stacked("stack"))
    never_merged = counted(stacked("stack", merged=None))

    assert {n: left_out[n] for n in READS_MERGES} == {
        n: never_merged[n] for n in READS_MERGES
    }


@pytest.mark.parametrize(
    "held",
    [{"h1", "h2", "h3"}, {"m1", "m2", "m3"}, {"h1", "h2", "h3", "m1", "m2", "m3"}],
    ids=["head", "merge commit", "both"],
)
def test_a_merge_into_another_branch_that_main_holds_is_counted_at_its_time(held):
    of = counted(stacked("stack"), held)
    into_main = counted(stacked("main"))

    assert {n: of[n] for n in READS_MERGES} == {n: into_main[n] for n in READS_MERGES}
    assert [c.when for c in of["merged-per-week"].basis] == [1000, 1000, 1000]


def test_a_merge_into_main_is_counted_whatever_main_holds():
    of = counted(stacked("main"))

    assert all(of[name].value is not None for name in READS_MERGES)
    assert len(of["merged-per-week"].basis) == 3


def test_a_shallow_clone_that_would_leave_a_merge_out_has_no_value_from_merges():
    of = counted(stacked("stack"), {"h1", "h2"}, shallow=True)

    for name in READS_MERGES:
        assert (of[name].value, of[name].note, of[name].basis) == (None, SHALLOW, ())


@pytest.mark.parametrize(
    ("base", "held"),
    [("main", frozenset()), ("stack", {"h1", "h2", "h3"})],
    ids=["into main", "held"],
)
def test_a_shallow_clone_that_leaves_no_merge_out_keeps_those_values(base, held):
    shallow = counted(stacked(base), held, shallow=True)
    whole = counted(stacked(base), held)

    others = set(READS_MERGES) - NEEDS_HISTORY
    assert {n: shallow[n] for n in others} == {n: whole[n] for n in others}


def test_a_way_of_working_a_value_out_that_is_not_one_fails_loudly():
    indicator = Indicator("x", "plan", "leading", "X")
    measure = Measure(indicator, "mode", basis=(Change("a", 1, 2),))

    with pytest.raises(AssertionError):
        _ = measure.value


@pytest.mark.parametrize(
    ("states", "found"),
    [
        ((State.DONE, State.DONE), {"a": ("api/x.py",)}),
        ((State.DONE, State.READY), {}),
        ((), {}),
    ],
)
def test_a_plans_files_are_given_once_every_task_of_it_is_done(states, found):
    plan, _ = parse(
        "intent/a/plan.md",
        "---\nkind: plan\n---\n# Plan\n\n## Files that change\n\n- api/x.py (new)\n",
    )
    tasks = [
        Task(f"a/{n}", "a", str(n), "t", "1", "1", (), (), "b", False, state)
        for n, state in enumerate(states)
    ]

    assert planned([plan], tasks) == found


NO_REMOTE = "there is no GitHub remote named origin"
NO_HOST = (
    "unable to expand placeholder in path: none of the git remotes configured for "
    "this repository point to a known GitHub host. To tell gh about a new GitHub "
    "host, please use `gh auth login`"
)
FROM_PULLS = (
    "intent-survival",
    "first-pass-merges",
    "plan-to-merge",
    "rework-cycles",
    "diff-matches-plan",
    "time-to-first-merge",
    "merged-per-week",
    "first-pass-ci",
    "review-time",
    "first-review",
    "gate-waiting",
)


@pytest.mark.parametrize(
    ("origin", "said", "note"),
    [
        (False, "", NO_REMOTE),
        (True, NO_HOST, NO_REMOTE),
        (True, "gh: Bad credentials (HTTP 401)", "GitHub did not answer"),
        (True, "", "GitHub did not answer"),
    ],
)
def test_the_note_says_why_the_pull_requests_were_not_read(origin, said, note):
    assert why_unread(origin, said) == note


def test_every_measure_from_pull_requests_gives_that_note_and_no_number():
    of_all = {m.indicator.name: m for m in measures(HISTORY, unread=NO_REMOTE)}

    noted = [name for name, m in of_all.items() if m.note == NO_REMOTE]
    assert sorted(noted) == sorted(FROM_PULLS)
    assert {of_all[name].value for name in noted} == {None}


def test_a_shallow_clone_still_says_so_of_the_diff_and_the_plan():
    of_all = measures(HISTORY, shallow=True, unread=NO_REMOTE)

    [found_] = [m for m in of_all if m.indicator.name == "diff-matches-plan"]
    assert found_.note == SHALLOW


def test_the_first_merged_intent_gives_a_value_to_what_the_quickstart_names():
    history = (
        commit(100, subject="Start intent claims"),
        commit(160, "intent/claims/intent.md"),
    )
    merged = pull(1, "intent/claims")
    of_all = {m.indicator.name: m for m in measures(history, [merged], {}, {})}

    for name in (
        "time-to-intent",
        "intent-survival",
        "gate-waiting",
        "time-to-first-merge",
        "merged-per-week",
    ):
        assert of_all[name].value is not None, name


def test_since_keeps_those_of_every_run_and_of_the_values_runs_alike():
    old, new = Change("a", 0, 100), Change("a", 1, 200)
    both = measures(HISTORY, evaluated=[new], recorded=[old, new])
    [rate] = [m for m in both if m.indicator.name == "eval-pass-rate"]

    assert (rate.value, len(rate.basis), rate.shown) == (1, 1, (old, new))
    assert since(rate, 150).shown == (new,)
    assert since(rate, 50).shown == (old, new)
    assert (since(rate, 300).value, since(rate, 300).shown) == (None, ())
