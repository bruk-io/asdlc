from asdlc.domain.lint import library
from asdlc.domain.requirements import Progress, Standing, lineage, requirements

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
