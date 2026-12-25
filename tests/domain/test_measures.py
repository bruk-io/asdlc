"""The measures worked out from commits."""

import pytest

from asdlc.domain.measures import INDICATORS, Commit, measures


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
