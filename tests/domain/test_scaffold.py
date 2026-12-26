import pytest

from asdlc.domain import scaffold
from asdlc.domain.documents import Kind, parse

TEMPLATE = (
    "---\nkind: task\nstep: <n>\n---\n# Task: <what gets built>\n\n## Done when\n"
)


def test_frontmatter_is_built_from_the_fields_and_the_body_kept():
    fields = {"step": "2", "delivers": ("R1", "R4"), "size": "3"}
    text = scaffold.document(Kind.TASK, TEMPLATE, fields, "the status panel")
    assert text == (
        "---\nkind: task\nstep: 2\ndelivers: [R1, R4]\nsize: 3\n---\n"
        "# Task: the status panel\n\n## Done when\n"
    )
    document, findings = parse("intent/claims/tasks/02-panel/task.md", text)
    assert findings == ()
    assert (document.title, document.meta["delivers"]) == (
        "the status panel",
        ("R1", "R4"),
    )


def test_without_a_title_the_templates_heading_stays():
    text = scaffold.document(Kind.TASK, TEMPLATE, {"step": "1", "delivers": ("R1",)})
    assert "# Task: <what gets built>" in text


@pytest.mark.parametrize(
    "title",
    [
        r"Match \d in paths",
        r"Keep C:\new working",
        r"Keep \1 and \g<0>",
        "Paths end in \\",
    ],
)
def test_a_titles_backslashes_are_written_as_given(title):
    text = scaffold.document(Kind.TASK, TEMPLATE, {"step": "1"}, title)
    assert f"# Task: {title}" in text.split("\n")


def test_a_title_read_from_an_intent_or_a_plan_step_is_written_as_given():
    intent, _ = parse(
        "intent/claims/intent.md",
        "---\nkind: intent\n---\n# Intent: Keep C:\\new working\n",
    )
    plan, _ = parse(
        "intent/claims/plan.md",
        "---\nkind: plan\n---\n# Plan: claims\n\n### Step 1: Match \\d in paths\n",
    )
    for read, title in (
        (intent.title, r"Keep C:\new working"),
        (plan.items[0].title, r"Match \d in paths"),
    ):
        text = scaffold.document(Kind.TASK, TEMPLATE, {"step": "1"}, read)
        assert f"# Task: {title}" in text.split("\n")


@pytest.mark.parametrize("name", ["claims-status", "01-status-endpoint", "a", "v2"])
def test_a_good_name(name):
    assert scaffold.well_named(name)


@pytest.mark.parametrize(
    "name", ["", "Claims", "claims status", "-claims", "a/b", "a.b"]
)
def test_a_bad_name(name):
    assert not scaffold.well_named(name)


def test_where_each_document_goes():
    assert scaffold.path(Kind.INTENT, "claims") == "intent/claims/intent.md"
    assert scaffold.path(Kind.PLAN, "claims") == "intent/claims/plan.md"
    assert (
        scaffold.path(Kind.TASK, "claims", "01-a") == "intent/claims/tasks/01-a/task.md"
    )
    assert (
        scaffold.path(Kind.PLAN, "claims", "01-a") == "intent/claims/tasks/01-a/plan.md"
    )


def test_a_closing_is_headed_closed_and_sits_beside_its_intent():
    template = "---\nkind: closed\n---\n# Closed: <title>\n\n## Why\n"
    text = scaffold.document(Kind.CLOSED, template, {"author": "a"}, "claims status")
    assert text == (
        "---\nkind: closed\nauthor: a\n---\n# Closed: claims status\n\n## Why\n"
    )
    assert scaffold.path(Kind.CLOSED, "claims") == "intent/claims/closed.md"


@pytest.mark.parametrize(
    "names, line",
    [(("b", "a:c"), "policies: [b, a:c]"), ((), "policies: []")],
)
def test_a_policies_line_is_replaced_where_it_is(names, line):
    before = "---\nkind: spec\npolicies: [old]\nother:  kept \n---\npolicies: body\n"
    assert scaffold.with_policies(before, names) == before.replace(
        "policies: [old]", line
    )


def test_a_missing_policies_line_is_added_under_kind():
    before = "---\nauthor: a\nkind: spec\n\nother: b\n---\n# Spec\n\n---\nno end"
    assert scaffold.with_policies(before, ["a"]) == before.replace(
        "kind: spec\n", "kind: spec\npolicies: [a]\n"
    )


@pytest.mark.parametrize("held", ["", "policies: [old]\r\n"])
def test_the_policies_line_takes_the_files_line_endings(held):
    before = f"---\r\nkind: spec\r\n{held}---\r\nbody\r\n"
    assert scaffold.with_policies(before, ["a"]) == (
        "---\r\nkind: spec\r\npolicies: [a]\r\n---\r\nbody\r\n"
    )


@pytest.mark.parametrize(
    "text", ["# Spec\n", "---\nkind: spec\n", "---\nauthor: a\n---\n"]
)
def test_there_is_no_place_for_policies_without_frontmatter_to_hold_it(text):
    assert scaffold.with_policies(text, ["a"]) is None
