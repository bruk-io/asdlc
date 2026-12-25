import pytest

from asdlc.domain.lint import library
from asdlc.domain.requirements import (
    Progress,
    Standing,
    in_default_list,
    lineage,
    requirement_ids,
    requirements,
)

# `old` is in force until `claims` replaces R1 and R3 and retires R2. `later`
# then replaces what `claims` wrote as its R2.
SPECS = {
    "intent/old/spec.md": (
        "---\nkind: spec\n---\n# Spec: old\n"
        "### R1: a\n### R2: b\n### R3: c\n### R4: d\n"
    ),
    "intent/claims/spec.md": (
        "---\nkind: spec\nretires: [old.R2]\n---\n# Spec: claims\n"
        "### R1: built\n- replaces: old.R1\n"
        "### R2: replaced\n"
        "### R3: not built\n- replaces: old.R3\n"
    ),
    "intent/claims/tasks/01-a/task.md": (
        "---\nkind: task\nstep: 1\ndelivers: [R1]\nsize: 2\n---\n# Task: a\n"
    ),
    "intent/later/spec.md": (
        "---\nkind: spec\n---\n# Spec: later\n### R1: e\n- replaces: claims.R2\n"
    ),
}
PLAN = (
    "---\nkind: plan\n---\n# Plan: claims\n## Files that change\n- a.py (new)\n"
    "## Order of work\n### Step 1: x\n- delivers: R1, R2, R3\n"
)
INTENTS = {
    f"intent/{slug}/intent.md": (
        f"---\nkind: intent\nauthor: a\n---\n# Intent: {slug}\n"
    )
    for slug in ("old", "claims", "later")
}
CLOSING = (
    "intent/claims/closed.md",
    "---\nkind: closed\nauthor: a\n---\n# Closed: claims\n## Why\nNo.\n",
)
BUILT = frozenset({"claims/01-a"})


def known(*, closed: bool):
    texts = [*INTENTS.items(), *SPECS.items(), ("intent/claims/plan.md", PLAN)]
    texts += [CLOSING] if closed else []
    documents, findings = library(texts)
    assert findings == ()
    return requirements(documents, BUILT)


def standings(*, closed: bool) -> dict[str, Standing]:
    return {r.id: r.standing for r in known(closed=closed)}


def test_a_closed_intents_requirements_are_retired_built_or_not():
    found = {r.id: r for r in known(closed=True)}
    built, unbuilt = found["claims.R1"], found["claims.R3"]
    assert (built.progress, built.standing) == (Progress.BUILT, Standing.RETIRED)
    assert (unbuilt.progress, unbuilt.standing) == (Progress.PLANNED, Standing.RETIRED)
    assert (built.retired_by, unbuilt.retired_by) == (None, None)


def test_a_closed_intents_requirement_that_was_replaced_stays_replaced():
    assert standings(closed=True)["claims.R2"] is Standing.REPLACED


def test_closing_changes_the_standing_of_no_other_intents_requirement():
    before, after = standings(closed=False), standings(closed=True)
    others = {id for id in before if not id.startswith("claims.")}
    assert {id: after[id] for id in others} == {id: before[id] for id in others}
    assert after["old.R1"] is Standing.REPLACED
    assert after["old.R2"] is Standing.RETIRED
    assert after["old.R3"] is Standing.REPLACED
    assert after["old.R4"] is Standing.IN_FORCE


def test_closing_changes_nothing_but_standing():
    def rest(closed: bool):
        return [
            (r.id, r.replaces, r.replaced_by, r.retired_by, r.tasks, r.progress)
            for r in known(closed=closed)
        ]

    assert rest(closed=True) == rest(closed=False)


def test_the_lineage_of_a_closed_requirement_that_replaced_another_holds_both():
    chain = lineage(known(closed=True), "claims.R1")
    assert [r.id for r in chain] == ["old.R1", "claims.R1"]


def progress(
    changed: frozenset[str] = frozenset(),
    done: frozenset[str] = frozenset(),
    *,
    planned: bool = True,
) -> dict[str, Progress]:
    texts = [*INTENTS.items(), *SPECS.items()]
    texts += [("intent/claims/plan.md", PLAN)] if planned else []
    documents, findings = library(texts)
    assert findings == ()
    return {r.id: r.progress for r in requirements(documents, done, changed)}


def test_a_merged_change_builds_the_requirements_of_an_intent_with_no_task():
    found = progress(frozenset({"old", "later"}))
    built = {id for id, stands in found.items() if stands is Progress.BUILT}
    assert built == {"old.R1", "old.R2", "old.R3", "old.R4", "later.R1"}


@pytest.mark.parametrize(
    ("planned", "expected"),
    [(True, Progress.PLANNED), (False, Progress.APPROVED)],
)
def test_with_no_merged_change_a_requirement_reads_as_its_documents_say(
    planned: bool, expected: Progress
):
    # `claims` without its task is the small intent with a plan, or with none.
    documents, findings = library(
        [
            *INTENTS.items(),
            ("intent/claims/spec.md", SPECS["intent/claims/spec.md"]),
            ("intent/old/spec.md", SPECS["intent/old/spec.md"]),
            *([("intent/claims/plan.md", PLAN)] if planned else []),
        ]
    )
    assert findings == ()

    def claims(changed: frozenset[str]) -> set[Progress]:
        found = requirements(documents, changed=changed)
        return {r.progress for r in found if r.id.startswith("claims.")}

    assert claims(frozenset()) == {expected}
    assert claims(frozenset({"old"})) == {expected}
    assert claims(frozenset({"claims"})) == {Progress.BUILT}


@pytest.mark.parametrize("done", [frozenset(), BUILT])
def test_a_merged_change_leaves_an_intent_with_a_task_as_it_was(done: frozenset[str]):
    before = progress(done=done)
    assert progress(frozenset({"claims"}), done) == before
    # R1 is what the task delivers, and no task delivers R3.
    assert before["claims.R1"] is (Progress.BUILT if done else Progress.IN_TASKS)
    assert before["claims.R3"] is Progress.PLANNED


<<<<<<< HEAD
# One requirement at each progress: R1 is built, R2 in tasks, R3 planned and R4
# approved.
EACH_PROGRESS = {
    "intent/a/spec.md": (
        "---\nkind: spec\n---\n# Spec: a\n### R1: w\n### R2: x\n### R3: y\n### R4: z\n"
    ),
    "intent/a/plan.md": (
        "---\nkind: plan\n---\n# Plan: a\n## Files that change\n- a.py (new)\n"
        "## Order of work\n### Step 1: x\n- delivers: R3\n"
    ),
    "intent/a/tasks/01-a/task.md": (
        "---\nkind: task\nstep: 1\ndelivers: [R1]\nsize: 2\n---\n# Task: a\n"
    ),
    "intent/a/tasks/02-b/task.md": (
        "---\nkind: task\nstep: 1\ndelivers: [R2]\nsize: 2\n---\n# Task: b\n"
    ),
}
UNMARKED = {
    "a.R1": Progress.BUILT,
    "a.R2": Progress.IN_TASKS,
    "a.R3": Progress.PLANNED,
    "a.R4": Progress.APPROVED,
}


def marked(accepted: frozenset[str] | None) -> dict[str, Progress]:
    documents, _ = library(EACH_PROGRESS.items())
    found = requirements(documents, frozenset({"a/01-a"}), accepted=accepted)
    return {r.id: r.progress for r in found}


def test_the_requirement_ids_are_those_the_specs_hold():
    documents, _ = library(EACH_PROGRESS.items())
    assert requirement_ids(documents) == frozenset(UNMARKED)


@pytest.mark.parametrize("id", UNMARKED)
def test_a_requirement_is_marked_only_when_its_id_is_not_given(id):
    without = marked(frozenset(UNMARKED) - {id})
    assert without == {**UNMARKED, id: Progress.NOT_ACCEPTED}
    assert marked(frozenset(UNMARKED))[id] is UNMARKED[id]


def test_nothing_is_marked_when_no_ids_are_given_at_all():
    assert marked(None) == UNMARKED


def test_an_empty_set_of_ids_marks_every_requirement():
    assert marked(frozenset()) == dict.fromkeys(UNMARKED, Progress.NOT_ACCEPTED)


def test_a_marked_requirement_is_not_in_the_default_list():
    documents, _ = library(EACH_PROGRESS.items())
    found = requirements(documents, accepted=frozenset({"a.R1"}))
    assert [r.id for r in found if in_default_list(r)] == ["a.R1"]
    assert {r.standing for r in found} == {Standing.IN_FORCE}


def test_an_accepted_requirement_that_is_replaced_is_not_in_the_default_list():
    found = {r.id: r for r in known(closed=False)}
    assert not in_default_list(found["old.R1"])
    assert in_default_list(found["old.R4"])
=======
@pytest.mark.parametrize(
    "fenced",
    [
        "~~~\n### R9: example\n~~~\n",
        "````\n```\n### R9: example\n```\n### R9: example\n````\n",
    ],
    ids=["tildes", "four backticks around a block"],
)
def test_a_requirement_inside_a_fence_is_not_listed(fenced):
    text = f"---\nkind: spec\n---\n# Spec: x\n### R1: a\n{fenced}### R2: b\n"
    intent = "---\nkind: intent\nauthor: a\n---\n# Intent: x\n"
    read, findings = library(
        [("intent/x/intent.md", intent), ("intent/x/spec.md", text)]
    )
    assert findings == ()
    assert [r.id for r in requirements(read, frozenset())] == ["x.R1", "x.R2"]
>>>>>>> origin/main
