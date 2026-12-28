import pytest

from asdlc.domain.documents import Finding
from asdlc.domain.lint import (
    about,
    known_slugs,
    library,
    library_under_policies,
    unreadable_of,
)
from asdlc.domain.policies import Policy

INTENT = "---\nkind: intent\nauthor: a\n---\n"
SPEC = "---\nkind: spec\n---\n"
PLAN = "---\nkind: plan\n---\n## Files that change\n- a.py\n## Order of work\n"
BASE = {
    "intent/old/intent.md": INTENT,
    "intent/old/spec.md": SPEC + "### R1: one\n### R2: two\n",
}


def task(step: int, delivers: str, extra: str = "") -> str:
    return f"---\nkind: task\nstep: {step}\ndelivers: [{delivers}]\n{extra}---\n"


def found(**files: str) -> list[str]:
    """The rules broken by the base plus `files`, keyed by path with `__` for `/`."""
    texts = BASE | {
        f"intent/{key.replace('__', '/')}.md": text for key, text in files.items()
    }
    return [finding.rule for finding in library(texts.items())[1]]


def test_the_base_is_clean():
    assert found() == []


def test_a_document_needs_the_one_before_it():
    assert found(new__spec=SPEC) == ["chain"]
    assert found(new__intent=INTENT, new__plan=PLAN) == ["chain"]
    assert found(old__tasks__a__task=task(1, "R1")) == ["chain"]


def test_a_citation_must_point_at_something():
    replaces = SPEC + "### R1: x\n- replaces: old.R9\n"
    assert found(new__intent=INTENT, new__spec=replaces) == ["replaces"]
    retires = "---\nkind: spec\nretires: [old.R9]\n---\n"
    assert found(new__intent=INTENT, new__spec=retires) == ["retires"]
    orphan = "---\nkind: intent\nauthor: a\nparent: nobody\n---\n"
    assert found(new__intent=orphan) == ["parent"]
    plan = PLAN + "### Step 1: x\n- delivers: R1, R2, R9\n"
    assert found(old__plan=plan) == ["delivers"]


def test_a_requirement_ends_only_once():
    twice = SPEC + "### R1: x\n- replaces: old.R1\n### R2: y\n- replaces: old.R1\n"
    assert found(new__intent=INTENT, new__spec=twice) == ["replaces"]


def test_an_intents_question_is_answered_or_carried_in_its_spec():
    asked = INTENT + "### Q1: who?\n"
    assert found(new__intent=asked, new__spec=SPEC) == ["questions"]
    vague = SPEC + "### Q1: who?\n- answer: later\n"
    assert found(new__intent=asked, new__spec=vague) == ["questions"]
    carried = SPEC + "### Q1: who?\n- answer: carried\n"
    assert found(new__intent=asked, new__spec=carried) == []


def test_a_spec_says_how_each_constraint_in_its_intent_is_met():
    intent = (
        INTENT + "## Constraints\n- No new login.\n- Reads stay under\n  50 a second.\n"
    )
    assert found(new__intent=intent, new__spec=SPEC) == ["constraints"] * 2
    title = "## How each constraint in the intent is met\n"
    head = title + "| Constraint | Met by |\n|---|---|\n"
    one = SPEC + head + "| No new login | The gateway token. |\n"
    assert found(new__intent=intent, new__spec=one) == ["constraints"]
    both = one + "| reads stay under 50 a second. | The cache. |\n"
    assert found(new__intent=intent, new__spec=both) == []


def test_a_constraint_is_a_list_item_that_someone_filled_in():
    prose = INTENT + "## Constraints\nNone beyond the existing ones.\n"
    assert found(new__intent=prose, new__spec=SPEC) == []
    untouched = INTENT + "## Constraints\n- <one thing that must not break>\n"
    assert found(new__intent=untouched, new__spec=SPEC) == []


@pytest.mark.parametrize("marker", ["*", "+", "1.", "2)"])
def test_a_constraint_with_any_list_marker_needs_a_row(marker):
    intent = INTENT + f"## Constraints\n{marker} No new login.\n"
    head = "## How each constraint in the intent is met\n"
    head += "| Constraint | Met by |\n|---|---|\n"
    assert found(new__intent=intent, new__spec=SPEC) == ["constraints"]
    assert found(new__intent=intent, new__spec=SPEC + head) == ["constraints"]
    met = SPEC + head + "| No new login | The gateway token. |\n"
    assert found(new__intent=intent, new__spec=met) == []
    untouched = INTENT + f"## Constraints\n{marker} <one thing that must not break>\n"
    assert found(new__intent=untouched, new__spec=SPEC) == []


def test_a_constraint_after_a_long_fence_needs_a_row():
    fence = "````\n```\n````\n"
    intent = INTENT + f"## Constraints\n{fence}* No new login.\n"
    head = "## How each constraint in the intent is met\n"
    head += "| Constraint | Met by |\n|---|---|\n"
    assert found(new__intent=intent, new__spec=SPEC + head) == ["constraints"]


def test_a_constraint_after_a_line_of_inline_backticks_needs_a_row():
    inline = "```just check``` exits 0.\n"
    intent = INTENT + f"{inline}## Constraints\n- No new login.\n"
    head = "## How each constraint in the intent is met\n"
    head += "| Constraint | Met by |\n|---|---|\n"
    assert found(new__intent=intent, new__spec=SPEC + head) == ["constraints"]


def test_a_thematic_break_is_not_a_constraint():
    intent = INTENT + "## Constraints\n* * *\n"
    assert found(new__intent=intent, new__spec=SPEC) == []


def test_every_requirement_reaches_a_step_and_every_step_a_task():
    assert found(old__plan=PLAN + "### Step 1: x\n- delivers: R1\n") == ["coverage"]
    plan = PLAN + "### Step 1: x\n- delivers: R1\n### Step 2: y\n- delivers: R2\n"
    assert found(old__plan=plan, old__tasks__a__task=task(1, "R1")) == ["coverage"]


ONLY_R1 = PLAN + "### Step 1: x\n- delivers: R1\n"
REPLACES_R2 = SPEC + "### R1: x\n- replaces: old.R2\n"
RETIRES_R2 = "---\nkind: spec\nretires: [old.R2]\n---\n"


@pytest.mark.parametrize("spec", [REPLACES_R2, RETIRES_R2], ids=["replaced", "retired"])
def test_a_plan_need_not_deliver_a_requirement_a_later_spec_ended(spec):
    assert found(old__plan=ONLY_R1, new__intent=INTENT, new__spec=spec) == []


def test_a_plan_need_not_deliver_a_closed_intents_requirement():
    plan = PLAN + "### Step 1: x\n"
    closed = CLOSED + "## Why\n\nNobody means to build it.\n"
    assert found(old__plan=plan, old__closed=closed) == []


def test_a_requirement_in_force_is_still_asked_of_the_plan_beside_an_ended_one():
    files = {
        "intent/old/spec.md": SPEC + "### R1: one\n### R2: two\n### R3: three\n",
        "intent/old/plan.md": ONLY_R1,
        "intent/new/intent.md": INTENT,
        "intent/new/spec.md": REPLACES_R2,
    }
    findings = library((BASE | files).items())[1]
    assert [(f.rule, f.message) for f in findings] == [
        ("coverage", "no step delivers old.R3")
    ]


def test_a_plan_and_a_task_may_still_name_a_replaced_requirement():
    plan = PLAN + "### Step 1: x\n- delivers: R1, R2\n"
    assert (
        found(
            old__plan=plan,
            old__tasks__a__task=task(1, "R2"),
            new__intent=INTENT,
            new__spec=REPLACES_R2,
        )
        == []
    )


def test_a_task_cites_a_real_step_and_real_siblings():
    plan = PLAN + "### Step 1: x\n- delivers: R1, R2\n"
    good = task(1, "R1")
    assert found(
        old__plan=plan, old__tasks__a__task=good, old__tasks__b__task=task(4, "R2")
    ) == ["step"]
    lonely = task(1, "R1", "depends: [b]\n")
    assert found(old__plan=plan, old__tasks__a__task=lonely) == ["depends"]


def test_a_step_may_hand_over_to_a_child_intent():
    plan = PLAN + "### Step 1: x\n- delivers: R1, R2\n### Step 2: y\n- intent: child\n"
    files = {"old__plan": plan, "old__tasks__a__task": task(1, "R1")}
    assert found(**files) == ["child"]
    assert found(**files, child__intent=INTENT) == ["child"]
    child = "---\nkind: intent\nauthor: a\nparent: old\n---\n"
    assert found(**files, child__intent=child) == []


CLOSED = "---\nkind: closed\nauthor: a\n---\n# Closed: old\n"


@pytest.mark.parametrize(
    "body",
    [
        "",
        "## Why\n",
        "## Why\n\n   \n## Other\nA reason in the wrong place.\n",
        "## Why\n\n<Why this intent is ended.>\n",
    ],
)
def test_a_closing_gives_a_reason(body):
    assert found(old__closed=CLOSED + body) == ["why"]


def test_a_closing_with_a_reason_is_clean():
    assert found(old__closed=CLOSED + "## Why\n\nNobody means to build it.\n") == []


def test_a_closing_needs_its_intent():
    assert found(new__closed=CLOSED + "## Why\nDropped.\n") == ["chain"]


def applying(names: str) -> dict[str, str]:
    """The base, with a second spec that says it applied these policies."""
    spec = f"---\nkind: spec\npolicies: [{names}]\n---\n"
    return BASE | {"intent/new/intent.md": INTENT, "intent/new/spec.md": spec}


def policy_findings(
    names: str,
    declared: tuple[Policy, ...] | None = None,
    skills: tuple[str, ...] | None = None,
) -> list[tuple[str, str]]:
    findings = library(applying(names).items(), declared, skills)[1]
    return [(finding.path, finding.rule) for finding in findings]


def test_a_name_no_list_declares_is_found_on_the_spec():
    findings = library(applying("pii, nobody").items(), (Policy("pii", "a", False),))[1]
    assert [(f.path, f.rule) for f in findings] == [("intent/new/spec.md", "policy")]
    assert "'nobody'" in findings[0].message


def test_a_retired_policy_stays_declared():
    assert policy_findings("old-rule", (Policy("old-rule", "a", True),)) == []


def test_with_an_empty_list_every_name_is_found():
    assert policy_findings("a, b", ()) == [("intent/new/spec.md", "policy")] * 2
    assert policy_findings("", ()) == []


def test_with_nothing_declared_given_no_name_is_judged():
    assert policy_findings("nobody") == []
    assert policy_findings("nobody", skills=()) == []


def test_a_repository_skill_in_use_with_no_skill_file_is_found_on_the_list():
    findings = library(BASE.items(), (Policy("pii", "a", False),), ("other",))[1]
    assert [(f.path, f.rule) for f in findings] == [
        (".asdlc/policies.md", "policy-skill")
    ]
    assert ".claude/skills/pii/SKILL.md" in findings[0].message


@pytest.mark.parametrize(
    ("policy", "skills"),
    [
        (Policy("pii", "a", False), ("pii",)),
        (Policy("pii", "a", True), ()),
        (Policy("plugin:pii", "a", False), ()),
        (Policy("pii", "a", False), None),
    ],
    ids=["has its file", "retired", "a plugin's", "no skills given"],
)
def test_no_skill_file_is_asked_of_these(policy, skills):
    assert policy_findings("", (policy,), skills) == []


LIST = "| Skill | Owner | Retired |\n|---|---|---|\n"


def under(listed_text: str | None, names: str = "pii") -> list[str]:
    findings = library_under_policies(applying(names).items(), listed_text, ())[1]
    return [finding.rule for finding in findings]


def test_the_library_is_judged_against_the_lists_text():
    assert under(LIST + "| plugin:pii | a | |\n", "plugin:pii") == []
    assert under(LIST + "| pii | a | |\n") == ["policy-skill"]
    assert under(None) == ["policy"]


def test_a_list_that_cannot_be_read_is_reported_and_nothing_is_judged_by_it():
    assert under(LIST + "| pii | | |\n", "nobody") == ["policy-list"]


def test_a_list_that_is_not_utf8_judges_no_name_and_still_checks_the_documents():
    texts = {**applying("nobody"), "intent/old/plan.md": "---\nkind: spec\n---\n"}
    findings = library_under_policies(texts.items(), None, (), list_undecodable=True)[1]
    found = {(f.path, f.rule) for f in findings}
    assert (".asdlc/policies.md", "policy-list") in found
    assert ("intent/old/plan.md", "kind") in found
    assert "policy" not in {rule for _, rule in found}


def test_what_concerns_an_intent_is_its_documents_and_the_policy_list():
    findings = tuple(
        Finding(path, "rule", "message")
        for path in (
            "intent/new/spec.md",
            "intent/newer/spec.md",
            ".asdlc/policies.md",
        )
    )
    assert [f.path for f in about(findings, "new")] == [
        "intent/new/spec.md",
        ".asdlc/policies.md",
    ]


def cut(**depends: str) -> dict[str, str]:
    """A plan of one step, and a task of it for each name, with what it waits for."""
    files = {"old__plan": PLAN + "### Step 1: x\n- delivers: R1, R2\n"}
    for name, others in depends.items():
        files[f"old__tasks__{name}__task"] = task(1, "R1", f"depends: [{others}]\n")
    return files


def lint_of(files: dict[str, str]) -> tuple[Finding, ...]:
    texts = BASE | {
        f"intent/{key.replace('__', '/')}.md": text for key, text in files.items()
    }
    return library(texts.items())[1]


def depends_findings(files: dict[str, str]) -> list[tuple[str, str, str]]:
    return [(f.path, f.rule, f.message) for f in lint_of(files)]


def cycle(first: str, names: str) -> tuple[str, str, str]:
    return (
        f"intent/old/tasks/{first}/task.md",
        "depends",
        f"{names} wait on each other: their depends make a cycle",
    )


def test_two_tasks_that_wait_on_each_other_are_found():
    assert depends_findings(cut(b="a", a="b")) == [cycle("a", "a, b")]


def test_a_longer_cycle_is_named_in_order():
    files = cut(d="b", c="d", a="c", b="a")
    assert depends_findings(files) == [cycle("a", "a, b, c, d")]


def test_separate_cycles_are_reported_separately():
    assert depends_findings(cut(c="d", d="c", a="b", b="a")) == [
        cycle("a", "a, b"),
        cycle("c", "c, d"),
    ]


def test_a_cycle_that_depends_on_another_is_still_its_own():
    assert depends_findings(cut(a="b, c", b="a", c="d", d="c")) == [
        cycle("a", "a, b"),
        cycle("c", "c, d"),
    ]


def test_cycles_that_share_a_task_are_one_group():
    files = cut(a="b", b="a, c", c="b")
    assert depends_findings(files) == [cycle("a", "a, b, c")]


def test_a_task_that_only_depends_on_a_cycle_is_not_named():
    assert depends_findings(cut(a="b", b="c", c="b")) == [cycle("b", "b, c")]


@pytest.mark.parametrize(
    "depends",
    [{"a": "b", "b": "c", "c": ""}, {"a": "", "b": "a", "c": "a", "d": "b, c"}],
    ids=["a chain", "a shared dependency"],
)
def test_depends_with_no_cycle_give_no_finding(depends):
    assert depends_findings(cut(**depends)) == []


@pytest.mark.parametrize("name", ["a", "nobody"], ids=["itself", "unknown"])
def test_a_name_that_is_not_another_task_makes_no_cycle(name):
    findings = depends_findings(cut(a=name, b="a"))
    assert [f[:2] for f in findings] == [("intent/old/tasks/a/task.md", "depends")]
    assert f"'{name}'" in findings[0][2]


def test_a_very_long_cycle_does_not_recurse():
    names = [f"t{n:04}" for n in range(1500)]
    files = cut(**dict(zip(names, names[1:] + names[:1], strict=True)))
    assert depends_findings(files) == [cycle(names[0], ", ".join(names))]


def test_each_intent_is_searched_for_its_own_cycles():
    files = cut(a="b", b="") | {
        "new__intent": INTENT,
        "new__spec": SPEC,
        "new__plan": PLAN + "### Step 1: x\n",
        "new__tasks__b__task": task(1, "", "depends: [a]\n"),
        "new__tasks__a__task": task(1, ""),
    }
    assert depends_findings(files) == []


def test_cycles_of_several_intents_are_reported_in_document_order():
    slugs = ["echo", "alpha", "delta", "bravo", "charlie"]
    files = {}
    for slug in slugs:
        files |= {
            f"{slug}__intent": INTENT,
            f"{slug}__spec": SPEC,
            f"{slug}__plan": PLAN + "### Step 1: x\n",
            f"{slug}__tasks__a__task": task(1, "", "depends: [b]\n"),
            f"{slug}__tasks__b__task": task(1, "", "depends: [a]\n"),
        }
    found = [f.path for f in lint_of(files) if "wait on each other" in f.message]
    assert found == [f"intent/{slug}/tasks/a/task.md" for slug in slugs]


def test_a_cycle_concerns_its_intent():
    findings = lint_of(cut(a="b", b="a"))
    assert [f.rule for f in about(findings, "old")] == ["depends"]


def replacing(**specs: list[str]) -> tuple[Finding, ...]:
    """Everything wrong with one intent per spec.

    Each spec is a list of what its requirements replace, in order, and "" is a
    requirement that replaces nothing.
    """
    texts = {}
    for slug, targets in specs.items():
        texts[f"intent/{slug}/intent.md"] = INTENT
        texts[f"intent/{slug}/spec.md"] = SPEC + "".join(
            f"### R{number}: x\n" + (f"- replaces: {target}\n" if target else "")
            for number, target in enumerate(targets, start=1)
        )
    return library(texts.items())[1]


def cycles(findings: tuple[Finding, ...]) -> list[tuple[str, str]]:
    """The cycle findings, as (path, message)."""
    return [
        (finding.path, finding.message)
        for finding in findings
        if finding.message.endswith(("replaces itself", "in a cycle"))
    ]


@pytest.mark.parametrize("target", ["R1", "a.R1"])
def test_a_requirement_that_replaces_itself_is_reported(target):
    assert about(replacing(a=[target]), "a") == (
        Finding("intent/a/spec.md", "replaces", "a.R1 replaces itself"),
    )


def test_two_requirements_that_replace_each_other_are_reported_once():
    assert replacing(a=["R2", "R1"]) == (
        Finding(
            "intent/a/spec.md",
            "replaces",
            "a.R1, a.R2 replace each other in a cycle",
        ),
    )


def test_a_cycle_across_specs_is_reported_on_each_spec_once():
    findings = replacing(a=["b.R1", "c.R1"], b=["a.R2"], c=["a.R1"])
    message = "a.R1, b.R1, a.R2, c.R1 replace each other in a cycle"
    assert len(findings) == 3
    for slug in "abc":
        assert about(findings, slug) == (
            Finding(f"intent/{slug}/spec.md", "replaces", message),
        )


@pytest.mark.parametrize("others", [{}, {"v1": [""]}])
def test_a_cycle_in_a_folder_with_a_dot_is_reported_on_its_own_spec(others):
    assert cycles(replacing(**{"v1.2": ["R1"]}, **others)) == [
        ("intent/v1.2/spec.md", "v1.2.R1 replaces itself")
    ]


def test_separate_cycles_are_each_reported_with_their_own_requirements():
    assert cycles(replacing(a=["R2", "R1", "R4", "R3"])) == [
        ("intent/a/spec.md", "a.R1, a.R2 replace each other in a cycle"),
        ("intent/a/spec.md", "a.R3, a.R4 replace each other in a cycle"),
    ]


def test_a_requirement_that_only_leads_into_a_cycle_is_not_named():
    assert [finding.message for finding in replacing(a=["R2", "R3", "R2"])] == [
        "a.R2 is replaced 2 times; one requirement replaces it, and a later one "
        "replaces that",
        "a.R2, a.R3 replace each other in a cycle",
    ]


def test_a_chain_of_replacements_is_not_a_cycle():
    assert replacing(a=["", "R1", "R2"], b=["a.R3"]) == ()


def test_a_very_long_cycle_is_reported():
    length = 5000
    targets = [f"R{number % length + 1}" for number in range(1, length + 1)]
    [(path, message)] = cycles(replacing(a=targets))
    assert path == "intent/a/spec.md"
    assert message.count("a.R") == length


def with_unreadable(
    files: dict[str, str], *unreadable: tuple[str, str]
) -> tuple[Finding, ...]:
    """Lint the base plus `files`, told of the entries that could not be read."""
    texts = BASE | {
        f"intent/{key.replace('__', '/')}.md": text for key, text in files.items()
    }
    for path, _ in unreadable:
        texts.pop(path, None)
    return library(texts.items(), unreadable=unreadable)[1]


@pytest.mark.parametrize(
    ("reason", "why"),
    [
        ("dangling-symlink", "it is a symlink to a file that is not there"),
        ("directory", "it is a directory"),
        ("not-utf-8", "it is not UTF-8 text"),
        ("permission", "you do not have permission to open it"),
        ("Too many levels of symbolic links", "Too many levels of symbolic links"),
    ],
)
@pytest.mark.parametrize("path", ["intent/old/tasks/a/plan.md", "intent/old/notes.md"])
def test_an_unreadable_entry_is_one_finding_that_says_why(path, reason, why):
    assert with_unreadable({}, (path, reason)) == (
        Finding(path, "unreadable", f"cannot be read: {why}"),
    )


@pytest.mark.parametrize(
    "path", ["intent/old/.#intent.md", "intent/new/tasks/a/.#task.md"]
)
def test_a_dangling_lock_file_says_nothing(path):
    files = {"new__spec": SPEC}
    assert with_unreadable(files, (path, "dangling-symlink")) == with_unreadable(files)


def test_a_lock_file_that_cannot_be_read_for_another_reason_is_reported():
    findings = with_unreadable({}, ("intent/old/.#intent.md", "not-utf-8"))
    assert [f.rule for f in findings] == ["unreadable"]


TWO_STEPS = PLAN + "### Step 1: x\n- delivers: R1\n### Step 2: y\n- delivers: R2\n"
CHILD = "---\nkind: intent\nauthor: a\nparent: {}\n---\n"

# Each case is the files, the one of them that cannot be read, the rule a readable
# document breaks when that one is absent, and the intent that rule is about.
HIDDEN = {
    "a spec's intent": ({"new__spec": SPEC}, "new__intent", "chain", "new"),
    "a plan's spec": (
        {"new__intent": INTENT, "new__plan": PLAN},
        "new__spec",
        "chain",
        "new",
    ),
    "a closing's intent": (
        {"new__closed": CLOSED + "## Why\n\nNot wanted.\n"},
        "new__intent",
        "chain",
        "new",
    ),
    "a task's plan.md": (
        {"old__tasks__a__task": task(9, "R1")},
        "old__plan",
        "chain",
        "old",
    ),
    "a task plan's task": (
        {"old__plan": TWO_STEPS, "old__tasks__a__plan": PLAN},
        "old__tasks__a__task",
        "chain",
        "old",
    ),
    "a parent": ({"new__intent": CHILD.format("up")}, "up__intent", "parent", "new"),
    "a child": (
        {"old__plan": TWO_STEPS + "### Step 3: z\n- intent: new\n"},
        "new__intent",
        "child",
        "old",
    ),
    "a replaced requirement": (
        {"new__intent": INTENT, "new__spec": SPEC + "### R1: x\n- replaces: up.R1\n"},
        "up__spec",
        "replaces",
        "new",
    ),
    "a retired requirement": (
        {
            "new__intent": INTENT,
            "new__spec": "---\nkind: spec\nretires: [up.R1]\n---\n",
        },
        "up__spec",
        "retires",
        "new",
    ),
    "a plan's delivery": (
        {"old__plan": TWO_STEPS + "### Step 3: z\n- delivers: up.R1\n"},
        "up__spec",
        "delivers",
        "old",
    ),
    "a task's delivery": (
        {"old__plan": TWO_STEPS, "old__tasks__a__task": task(1, "up.R1")}
        | {"old__tasks__b__task": task(2, "R2")},
        "up__spec",
        "delivers",
        "old",
    ),
    "a task's own intent's delivery": (
        {"new__intent": INTENT, "new__plan": PLAN + "### Step 1: x\n"}
        | {"new__tasks__a__task": task(1, "R1")},
        "new__spec",
        "delivers",
        "new",
    ),
    "a dependency": (
        {"old__plan": TWO_STEPS, "old__tasks__a__task": task(1, "R1", "depends: [b]\n")}
        | {"old__tasks__c__task": task(2, "R2")},
        "old__tasks__b__task",
        "depends",
        "old",
    ),
    "the task cut from a step": (
        {"old__plan": TWO_STEPS, "old__tasks__a__task": task(1, "R1")},
        "old__tasks__b__task",
        "coverage",
        "old",
    ),
}


@pytest.mark.parametrize(
    ("files", "unread", "rule", "concerned"), HIDDEN.values(), ids=HIDDEN
)
def test_a_readable_document_is_not_told_an_unreadable_one_is_missing(
    files, unread, rule, concerned
):
    path = f"intent/{unread.replace('__', '/')}.md"
    others = {key: text for key, text in files.items() if key != unread}
    assert rule in [f.rule for f in with_unreadable(others)]
    (only,) = with_unreadable(others, (path, "not-utf-8"))
    assert (only.path, only.rule, only.concerns) == (path, "unreadable", (concerned,))


def test_an_unreadable_document_does_not_hide_another_fault():
    files = {"new__spec": SPEC + "### R1: x\n- replaces: old.R9\n"}
    findings = with_unreadable(files, ("intent/new/intent.md", "directory"))
    assert [f.rule for f in findings] == ["unreadable", "replaces"]


def test_about_an_intent_takes_the_unreadable_document_a_finding_was_left_out_for():
    findings = with_unreadable(
        {"new__intent": CHILD.format("up")},
        ("intent/up/intent.md", "permission"),
        ("intent/elsewhere/intent.md", "permission"),
    )
    assert [f.path for f in about(findings, "new")] == ["intent/up/intent.md"]


def test_the_policy_list_does_not_drop_what_could_not_be_read():
    unreadable = (("intent/old/notes.md", "directory"),)
    findings = library_under_policies(BASE.items(), None, (), unreadable)[1]
    assert [f.path for f in findings] == ["intent/old/notes.md"]


def test_an_intent_with_nothing_readable_is_still_known():
    unreadable = [
        ("intent/lone/intent.md", "not-utf-8"),
        ("intent/notes.md", "not-utf-8"),
        ("intent/locked/.#intent.md", "dangling-symlink"),
    ]
    documents, findings = library([], unreadable=unreadable)
    assert known_slugs(documents, findings) == ("lone",)


def test_the_unreadable_documents_of_an_intent_are_its_own_and_documents():
    unreadable = [
        ("intent/a/spec.md", "not-utf-8"),
        ("intent/a/tasks/01-x/task.md", "directory"),
        ("intent/a/notes.md", "not-utf-8"),
        ("intent/a/.#intent.md", "dangling-symlink"),
        ("intent/b/plan.md", "permission"),
    ]
    _, findings = library([], unreadable=unreadable)
    assert unreadable_of(findings, "a") == (
        "intent/a/spec.md",
        "intent/a/tasks/01-x/task.md",
    )


def test_a_dotted_folders_requirements_are_judged_as_any_others_are():
    dotted = {
        "intent/v2.1/intent.md": INTENT,
        "intent/v2.1/spec.md": SPEC + "### R1: one\n",
        "intent/v2.1/plan.md": PLAN,
    }
    uncovered = library(dotted.items())[1]
    assert [(f.rule, f.message) for f in uncovered] == [
        ("coverage", "no step delivers v2.1.R1")
    ]
    twice = dotted | {
        "intent/v2.1/plan.md": PLAN + "### Step 1: x\n- delivers: v2.1.R2, v2.1.R3\n",
        "intent/v2.1/spec.md": SPEC
        + "### R1: one\n"
        + "### R2: two\n- replaces: v2.1.R1\n"
        + "### R3: three\n- replaces: v2.1.R1\n",
    }
    replaced = library(twice.items())[1]
    assert [(f.path, f.rule) for f in replaced] == [("intent/v2.1/spec.md", "replaces")]
    assert "is replaced 2 times" in replaced[0].message
