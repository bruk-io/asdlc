import pytest

from asdlc.domain import documents
from asdlc.domain.documents import Kind, Mark

SPEC = """---
kind: spec
policies: [pii-in-logs, api-versioning]
---
# Spec: claims status

### R1: A customer can see their claim's status

Detail that is not a property.

### R2: Status updates within 2 seconds
- replaces: other.R3
"""


def rules(findings):
    return [finding.rule for finding in findings]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("intent/claims/intent.md", (Kind.INTENT, "claims", None)),
        ("intent/claims/spec.md", (Kind.SPEC, "claims", None)),
        ("intent/claims/plan.md", (Kind.PLAN, "claims", None)),
        ("intent/claims/tasks/01-a/task.md", (Kind.TASK, "claims", "01-a")),
        ("intent/claims/tasks/01-a/plan.md", (Kind.PLAN, "claims", "01-a")),
        ("intent/claims/closed.md", (Kind.CLOSED, "claims", None)),
    ],
)
def test_a_path_says_what_a_document_is(path, expected):
    assert documents.place(path) == expected


@pytest.mark.parametrize(
    "path",
    [
        "intent/claims.md",
        "intent/claims/notes.md",
        "intent/claims/tasks/task.md",
        "spec/claims.md",
        "intent/a/b/intent.md",
        "intent/claims/tasks/01-a/closed.md",
    ],
)
def test_any_other_path_is_not_a_document(path):
    assert documents.place(path) is None


def test_frontmatter_is_flat_keys_with_a_value_or_an_inline_list():
    text = "---\nkind: task\nstep: 2\ndelivers: [R1, R4]\ndepends: []\n---\n# Task\n"
    meta, body, problems = documents.frontmatter(text)
    assert meta == {
        "kind": "task",
        "step": "2",
        "delivers": ("R1", "R4"),
        "depends": (),
    }
    assert (body, problems) == ("# Task\n", ())


@pytest.mark.parametrize("text", ["# Intent\n", "---\nkind: intent\n# open\n", ""])
def test_a_file_without_frontmatter_says_so(text):
    assert len(documents.frontmatter(text)[2]) == 1


def test_nested_frontmatter_is_refused():
    text = "---\nkind: spec\npolicies:\n  - pii\nkind: spec\n---\n"
    assert len(documents.frontmatter(text)[2]) == 3


def test_a_spec_and_the_headings_others_cite():
    spec, findings = documents.parse("intent/claims/spec.md", SPEC)
    assert findings == ()
    assert (spec.kind, spec.slug) == (Kind.SPEC, "claims")
    assert spec.meta["policies"] == ("pii-in-logs", "api-versioning")
    assert [(i.mark, i.number, i.title, dict(i.props)) for i in spec.items] == [
        (
            Mark.REQUIREMENT,
            1,
            "A customer can see their claim's status",
            {},
        ),
        (
            Mark.REQUIREMENT,
            2,
            "Status updates within 2 seconds",
            {"replaces": "other.R3"},
        ),
    ]


def test_a_heading_inside_a_code_fence_is_not_an_item():
    text = "---\nkind: spec\n---\n```\n### R9: an example\n```\n### R1: the real one\n"
    spec, findings = documents.parse("intent/claims/spec.md", text)
    assert ([item.number for item in spec.items], findings) == ([1], ())


SPEC_PATH = "intent/claims/spec.md"
INTENT_PATH = "intent/claims/intent.md"
PLAN_PATH = "intent/claims/plan.md"


@pytest.mark.parametrize(
    ("path", "text", "rule"),
    [
        pytest.param(SPEC_PATH, "---\nkind: plan\n---\n", "kind", id="wrong-kind"),
        pytest.param(
            SPEC_PATH,
            "---\nkind: spec\nowner: x\n---\n",
            "frontmatter",
            id="unknown-key",
        ),
        pytest.param(
            INTENT_PATH, "---\nkind: intent\n---\n", "frontmatter", id="missing-key"
        ),
        pytest.param(
            INTENT_PATH,
            "---\nkind: intent\nauthor: [a, b]\n---\n",
            "frontmatter",
            id="list-for-one-value",
        ),
        pytest.param(
            SPEC_PATH,
            "---\nkind: spec\n---\n### R1: a\n### R3: c\n",
            "numbering",
            id="number-skipped",
        ),
        pytest.param(
            SPEC_PATH,
            "---\nkind: spec\n---\n### R1: a\n### R1: b\n",
            "numbering",
            id="number-repeated",
        ),
        pytest.param(
            INTENT_PATH,
            "---\nkind: intent\nauthor: a\n---\n### R1: a\n",
            "heading",
            id="heading-of-another-kind",
        ),
        pytest.param(
            SPEC_PATH,
            "---\nkind: spec\n---\n### R1 no colon\n",
            "heading",
            id="nearly-a-heading",
        ),
        pytest.param(
            SPEC_PATH,
            "---\nkind: spec\n---\n### R1: a\n- owner: x\n",
            "property",
            id="unknown-property",
        ),
        pytest.param(
            PLAN_PATH,
            "---\nkind: plan\n---\n## Risks\n- none\n",
            "files",
            id="no-files",
        ),
        pytest.param(
            PLAN_PATH,
            "---\nkind: plan\n---\n## Files that change\nThe usual ones.\n",
            "files",
            id="files-not-listed",
        ),
        pytest.param(
            PLAN_PATH,
            "---\nkind: plan\n---\n## Files that change\n- <a file this changes>\n",
            "files",
            id="files-left-as-the-template",
        ),
    ],
)
def test_what_is_wrong_inside_one_document(path, text, rule):
    assert rules(documents.parse(path, text)[1]) == [rule]


def test_a_plan_that_names_a_file_is_clean():
    text = "---\nkind: plan\n---\n## Files that change\n- api/status.py (new)\n"
    assert documents.parse(PLAN_PATH, text)[1] == ()


def test_a_body_splits_into_its_sections():
    fence = "```\n## not a heading\n```\n"
    body = f"# Plan: x\n## Files that change\n\n- a.py\n{fence}## Risks\nNone.\n"
    assert dict(documents.sections(body)) == {
        "Files that change": ("- a.py", "```", "## not a heading", "```"),
        "Risks": ("None.",),
    }


def test_list_items_are_read_whole_and_a_placeholder_is_not_an_entry():
    lines = ("Some prose.", "- one", "- two is", "  wrapped", "- <fill me in>")
    assert documents.bullets(lines) == ("one", "two is wrapped", "<fill me in>")
    assert documents.filled(documents.bullets(lines)) == ("one", "two is wrapped")


@pytest.mark.parametrize("marker", ["-", "*", "+", "1.", "2)", "10."])
def test_a_constraint_is_read_without_its_list_marker(marker):
    lines = ("Some prose.", f"{marker} one", f"{marker} two is", "  wrapped")
    assert documents.constraint_items(lines) == ("one", "two is wrapped")


@pytest.mark.parametrize(
    "line", ["* * *", "***", "*  *  * * ", "*one", "1.5 a", "  * a"]
)
def test_a_line_that_starts_no_list_item_is_not_a_constraint(line):
    assert documents.constraint_items((line,)) == ()


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_only_a_dash_line_is_a_constraint_inside_a_code_fence(fence):
    other = "~~~" if fence == "```" else "```"
    lines = (
        "- one",
        fence,
        "* starred",
        "+ plussed",
        other,
        "1. numbered",
        "- dashed",
        fence,
        "* after",
    )
    assert documents.constraint_items(lines) == ("one", "dashed", "after")


@pytest.mark.parametrize("run", ["````", "~~~~"])
@pytest.mark.parametrize("closers", [0, 1], ids=["after_one", "between_two"])
def test_a_shorter_run_inside_a_long_fence_ends_nothing(run, closers):
    short = run[:3]
    marked = ("* starred", "+ plussed", "1. numbered")
    lines = (run, short, *marked, *[short] * closers, run)
    assert documents.constraint_items(lines) == ()


@pytest.mark.parametrize("marker", ["-", "*", "+", "1.", "2)"])
def test_a_constraint_after_a_long_fence_with_a_shorter_run_is_read(marker):
    lines = ("````", "```", "````", f"{marker} after")
    assert documents.constraint_items(lines) == ("after",)


@pytest.mark.parametrize(
    "opening",
    [("```",), ("~~~",), ("````",), ("    ````", "```")],
    ids=["backticks", "tildes", "long", "indented_long"],
)
@pytest.mark.parametrize("marker", ["*", "+", "1."])
def test_a_fence_left_open_hides_no_constraint(opening, marker):
    lines = (*opening, f"{marker} after")
    assert documents.constraint_items(lines) == ("after",)


def test_a_closed_fence_before_an_open_one_still_hides_its_lines():
    lines = ("```", "* hidden", "```", "````", "* starred", "+ plussed", "1. one")
    assert documents.constraint_items(lines) == ("starred", "plussed", "one")


def test_a_tables_rows_are_its_cells_without_the_header():
    lines = ("| Constraint | Met by |", "| :--- | ---: |", "| a \\| b | R1 |", "prose")
    assert documents.table_rows(lines) == (("a | b", "R1"),)


def test_state_cannot_be_written_into_a_document():
    """Status is worked out, so neither frontmatter nor a requirement can hold it."""
    text = "---\nkind: spec\nstatus: approved\n---\n### R1: a\n- state: built\n"
    assert rules(documents.parse(SPEC_PATH, text)[1]) == ["frontmatter", "property"]


def test_a_requirement_no_longer_carries_an_area():
    text = "---\nkind: spec\n---\n### R1: a\n- area: status\n"
    assert rules(documents.parse(SPEC_PATH, text)[1]) == ["property"]


def test_a_property_written_twice_under_one_heading_is_a_finding():
    """The second line would win and the first be dropped, with nothing said."""
    text = (
        "---\nkind: spec\n---\n"
        "### R1: a\n- replaces: old.R1\n- replaces: old.R2\n- replaces: old.R3\n"
    )
    document, findings = documents.parse(SPEC_PATH, text)
    assert [(found.rule, found.message) for found in findings] == [
        (
            "property",
            "R1 has '- replaces:' more than once, and only the last would count. "
            "A heading takes a property once: to end two requirements, write a "
            "requirement for each",
        )
    ]
    assert document.items[0].repeated == ("replaces",)


def test_a_step_that_delivers_on_two_lines_is_told_to_use_one():
    text = (
        "---\nkind: plan\n---\n## Files that change\n\n- a.py\n\n"
        "### Step 1: a\n- delivers: R1\n- delivers: R2\n"
    )
    messages = [found.message for found in documents.parse(PLAN_PATH, text)[1]]
    assert messages == [
        "Step 1 has '- delivers:' more than once, and only the last would count. "
        "A heading takes a property once: list what a step delivers on one line, "
        "as 'R1, R2'"
    ]


def test_each_property_written_once_is_no_finding():
    spec = "---\nkind: spec\n---\n### R1: a\n- replaces: old.R1\n### R2: b\n"
    document, findings = documents.parse(SPEC_PATH, spec)
    assert findings == ()
    assert [item.repeated for item in document.items] == [(), ()]


def test_a_concern_with_no_owner_is_a_finding():
    text = "---\nkind: spec\n---\n### C1: nobody load tested the cache\n"
    findings = documents.parse(SPEC_PATH, text)[1]
    assert [(found.rule, found.message) for found in findings] == [
        (
            "owner",
            "C1 names no owner: put '- owner: <who decides>' on the line under its "
            "heading. A line lower down is not read as its owner",
        )
    ]


def test_an_owner_under_the_concerns_text_is_not_its_owner():
    text = (
        "---\nkind: spec\n---\n"
        "### C1: nobody load tested the cache\n\nIt may fall over.\n"
        "- owner: the claims team\n"
    )
    assert rules(documents.parse(SPEC_PATH, text)[1]) == ["owner"]


def test_a_concern_with_its_owner_under_the_heading_is_no_finding():
    text = (
        "---\nkind: spec\n---\n"
        "### C1: nobody load tested the cache\n- owner: the claims team\n\n"
        "It may fall over.\n"
    )
    assert documents.parse(SPEC_PATH, text)[1] == ()


def test_a_file_in_the_wrong_place_is_no_document():
    document, findings = documents.parse("intent/claims/notes.md", "anything")
    assert (document, rules(findings)) == (None, ["place"])


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("# Intent: claims status self-service\n", "claims status self-service"),
        ("\n# Task: the status panel\n## Done when\n", "the status panel"),
        ("# Closed: claims status\n", "claims status"),
        ("# A heading with no kind\n", "A heading with no kind"),
        ("## Only a second-level heading\n", ""),
    ],
)
def test_a_documents_title_is_its_first_heading_without_its_kind(body, expected):
    assert documents.title(body) == expected


def test_a_closing_has_an_author():
    text = "---\nkind: closed\nauthor: a\n---\n# Closed: claims\n## Why\nDropped.\n"
    document, findings = documents.parse("intent/claims/closed.md", text)
    assert findings == ()
    assert (document.kind, document.title) == (Kind.CLOSED, "claims")


@pytest.mark.parametrize(
    ("text", "rule"),
    [
        ("---\nkind: closed\n---\n", "frontmatter"),
        ("---\nkind: closed\nauthor: a\nparent: b\n---\n", "frontmatter"),
        ("---\nkind: closed\nauthor: a\n---\n### Q1: why?\n", "heading"),
    ],
)
def test_what_is_wrong_inside_a_closing(text, rule):
    assert rules(documents.parse("intent/claims/closed.md", text)[1]) == [rule]


def spec_with(body):
    text = f"---\nkind: spec\n---\n# Spec: b\n\n## Requirements\n\n{body}\n"
    return documents.parse("intent/b/spec.md", text)


HEADING = "### R1: Status updates"

# Each way the line is written and not read, and the line that is to be quoted.
UNREAD = [
    pytest.param("- replaces:a.R1", "- replaces:a.R1", id="no-space"),
    pytest.param("- Replaces: a.R1", "- Replaces: a.R1", id="capital"),
    pytest.param("* replaces: a.R1", "* replaces: a.R1", id="asterisk"),
    pytest.param(
        "Some detail.\n\n- replaces: a.R1", "- replaces: a.R1", id="after-detail"
    ),
    pytest.param("## Design\n\n- replaces: a.R1", "- replaces: a.R1", id="in-design"),
]


@pytest.mark.parametrize(("shape", "line"), UNREAD)
def test_a_replaces_line_that_was_not_read_is_a_finding(shape, line):
    spec, findings = spec_with(f"{HEADING}\n{shape}")
    assert findings == (
        documents.Finding(
            "intent/b/spec.md",
            "property",
            f"'{line}' was not read, so it replaces nothing: write "
            "'- replaces: <intent>.R<n>' directly under the requirement's heading",
        ),
    )
    assert "replaces" not in spec.items[0].props


@pytest.mark.parametrize(
    "line",
    [
        "+ replaces: a.R1",
        "  - replaces: a.R1",
        "- replaces : a.R1",
        "- REPLACES:r12",
        "- Replaces: `a.r1`",
        "* replaces: claims-status.R3, which is slow",
    ],
)
def test_any_spelling_of_the_line_that_names_a_requirement_is_reported(line):
    findings = spec_with(f"{HEADING}\n\nDetail.\n\n{line}")[1]
    assert rules(findings) == ["property"]


@pytest.mark.parametrize(
    "lines",
    [
        "- replaces: a.R1",
        "- replaces: a.R1\n- answer: x",
        "- answer: x\n- replaces: a.R1",
    ],
)
def test_a_replaces_line_under_its_heading_is_read_and_not_reported(lines):
    spec, findings = spec_with(f"{HEADING}\n{lines}")
    assert spec.items[0].props["replaces"] == "a.R1"
    assert not [f for f in findings if "was not read" in f.message]


@pytest.mark.parametrize(
    ("opening", "closing"),
    [
        ("```", "```"),
        ("  ```text", "  ```"),
        ("\t```", "\t```"),
        ("\t~~~", "\t~~~"),
        ("~~~", "~~~"),
    ],
    ids=["backticks", "indented", "tab-backticks", "tab-tildes", "tildes"],
)
@pytest.mark.parametrize(("shape", "line"), UNREAD)
def test_a_replaces_line_inside_a_code_fence_is_an_example(
    opening, closing, shape, line
):
    spec, findings = spec_with(f"{HEADING}\n\n{opening}\n{shape}\n{closing}")
    assert findings == ()
    assert all("replaces" not in item.props for item in spec.items)


def test_a_fence_is_closed_only_by_the_marker_that_opened_it():
    body = f"{HEADING}\n\n```\n~~~\n```\n\n- Replaces: a.R1"
    assert rules(spec_with(body)[1]) == ["property"]


@pytest.mark.parametrize(
    "line",
    [
        "- Replaces: the old script",
        "- Replaces: R2D2",
        "- replace: a.R1",
        "replaces: a.R1",
    ],
)
def test_a_line_that_is_not_a_replaces_item_is_prose(line):
    assert spec_with(f"{HEADING}\n\nDetail.\n\n{line}")[1] == ()


def test_only_a_spec_is_read_for_an_unread_replaces_line():
    text = "---\nkind: intent\nauthor: a\n---\n# Intent: a\n\n* replaces: a.R1\n"
    assert documents.parse("intent/a/intent.md", text)[1] == ()


@pytest.mark.parametrize(
    "opening,closing",
    [
        ("```", "```"),
        ("```md", "``` and text after it"),
        ("~~~", "~~~"),
        ("~~~ text", "~~~ more"),
        ("````", "````"),
        ("~~~~", "~~~~"),
        ("```", "`````"),
        ("~~~", "~~~~~"),
    ],
)
def test_the_lines_of_a_fence_include_its_opening_and_closing(opening, closing):
    lines = ["before", opening, "inside", closing, "after"]
    assert documents.fences(lines) == (frozenset({1, 2, 3}), None)


@pytest.mark.parametrize(
    "opening,inside",
    [
        ("````", "```"),
        ("~~~~", "~~~"),
        ("```", "~~~"),
        ("~~~", "```"),
        ("````", "~~~~"),
        ("~~~~", "````"),
    ],
)
def test_a_shorter_run_or_the_other_character_does_not_close_a_fence(opening, inside):
    lines = [opening, inside, "text", opening, "after"]
    assert documents.fences(lines) == (frozenset({0, 1, 2, 3}), None)


@pytest.mark.parametrize("run", ["```", "~~~", "````", "~~~~~"])
def test_a_fence_left_open_runs_to_the_end_and_gives_its_opening_run(run):
    lines = ["before", f"{run}md", "inside", ""]
    assert documents.fences(lines) == (frozenset({1, 2, 3}), run)


def test_only_the_last_fence_can_be_left_open():
    lines = ["```", "```", "between", "~~~~", "inside"]
    assert documents.fences(lines) == (frozenset({0, 1, 3, 4}), "~~~~")


@pytest.mark.parametrize("line", ["``", "~~", "text ```", "text ~~~", "`~~"])
def test_a_line_that_starts_with_no_run_opens_no_fence(line):
    assert documents.fences([line, "text"]) == (frozenset(), None)


def test_an_indented_run_is_read_only_when_asked_for():
    lines = ["  ~~~", "inside", "    ~~~", "after"]
    assert documents.fences(lines) == (frozenset(), None)
    assert documents.fences(lines, indented=True) == (frozenset({0, 1, 2}), None)


def test_an_indented_run_does_not_close_a_fence_read_from_the_start_of_a_line():
    assert documents.fences(["~~~", "  ~~~"]) == (frozenset({0, 1}), "~~~")


INLINE = "```just check``` exits 0."


@pytest.mark.parametrize(
    ("line", "indented"),
    [(INLINE, False), (INLINE, True), (f"  {INLINE}", True), (f"\t{INLINE}", True)],
)
def test_a_line_of_inline_backticks_opens_no_fence(line, indented):
    lines = [line, "text"]
    assert documents.fences(lines, indented=indented) == (frozenset(), None)


@pytest.mark.parametrize("indented", [False, True])
def test_a_line_of_inline_backticks_closes_no_fence(indented):
    lines = ["```", INLINE, "text"]
    assert documents.fences(lines, indented=indented) == (frozenset({0, 1, 2}), "```")
    closed = documents.fences([*lines, "```", "after"], indented=indented)
    assert closed == (frozenset({0, 1, 2, 3}), None)


def test_every_requirement_after_a_line_of_inline_backticks_is_read():
    text = SPEC_FRONT + f"# A\n### R1: a\n{INLINE}\n### R2: b\n### R3: c\n"
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert [item.number for item in document.items] == [1, 2, 3]


def test_a_line_of_inline_backticks_in_a_fence_does_not_end_it():
    text = SPEC_FRONT + "# A\n```\n```x``` y\n### R9: e\n```\n"
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert document.items == ()


@pytest.mark.parametrize("run", ["~~~", "~~~~", "```", "````", "`````"])
@pytest.mark.parametrize("kind", ["intent", "spec"])
def test_a_fence_never_closed_is_a_finding(kind, run):
    path = f"intent/a/{kind}.md"
    author = "author: x\n" if kind == "intent" else ""
    text = f"---\nkind: {kind}\n{author}---\n# A\n{run}md\nan example\n"
    _, findings = documents.parse(path, text)
    assert rules(findings) == ["fence"]
    assert f"'{run}' is never closed" in findings[0].message


@pytest.mark.parametrize(
    "block",
    [
        "~~~\nan example\n~~~",
        "````\n```\n````",
        "```\nan example\n```",
        "  ~~~\nan unclosed indented fence",
    ],
)
def test_a_closed_fence_or_an_unclosed_indented_one_is_no_fence_finding(block):
    _, findings = spec_with(block)
    assert "fence" not in rules(findings)


def placeholders_in(path, text):
    _, findings = documents.parse(path, text)
    return [f for f in findings if f.rule == "placeholder"]


def assert_placeholder(path, text, placeholder):
    [finding] = placeholders_in(path, text)
    assert finding.path == path
    assert f"'{placeholder}'" in finding.message


def test_a_title_that_is_a_placeholder_is_reported():
    assert_placeholder(
        "intent/a/spec.md",
        "---\nkind: spec\n---\n# Spec: <the intent's title>\n",
        "<the intent's title>",
    )


@pytest.mark.parametrize(
    ("kind", "heading"),
    [
        ("spec", "### R1: <one thing that must be true>"),
        ("spec", "### Q1: <the question>"),
        ("spec", "### C1: <something that could go wrong>\n- owner: x"),
        ("plan", "### Step 1: <one piece of the work>"),
    ],
)
def test_an_item_title_that_is_a_placeholder_is_reported(kind, heading):
    text = f"---\nkind: {kind}\n---\n# A\n\n{heading}\n"
    placeholder = heading.partition(": ")[2].partition("\n")[0]
    assert_placeholder(f"intent/a/{kind}.md", text, placeholder)


def test_a_property_value_that_is_a_placeholder_is_reported():
    assert_placeholder(
        "intent/a/spec.md",
        "---\nkind: spec\n---\n# A\n\n### C1: A risk\n- owner: <who decides>\n",
        "<who decides>",
    )


def test_a_frontmatter_value_that_is_a_placeholder_is_reported():
    assert_placeholder(
        "intent/a/intent.md",
        "---\nkind: intent\nauthor: <who asked for this>\n---\n# A\n",
        "<who asked for this>",
    )


def test_a_frontmatter_list_entry_that_is_a_placeholder_is_reported():
    assert_placeholder(
        "intent/a/tasks/01-a/task.md",
        "---\nkind: task\nstep: 1\ndelivers: [R1]\n"
        "depends: [<another task's folder name>]\n---\n# A\n",
        "<another task's folder name>",
    )


@pytest.mark.parametrize("value", ["intent/<slug>", "<slug> and <task>"])
def test_angle_brackets_as_part_of_a_title_or_value_are_not_reported(value):
    text = (
        f"---\nkind: spec\npolicies: [{value}]\n---\n# {value}\n\n"
        f"### C1: {value}\n- owner: {value}\n"
    )
    assert placeholders_in("intent/a/spec.md", text) == []


def test_a_heading_inside_a_fence_of_three_backticks_is_not_judged():
    text = (
        "---\nkind: spec\n---\n# A\n\n```\n### C1: <a risk>\n"
        "- owner: <who decides>\n```\n"
    )
    assert placeholders_in("intent/a/spec.md", text) == []


SPEC_FRONT = "---\nkind: spec\n---\n"


def test_a_heading_inside_a_tilde_fence_is_not_read():
    text = SPEC_FRONT + (
        "# Spec: x\n### R1: real\n~~~\n### R1: example\n## Design\n~~~\n"
    )
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert [(item.number, item.title) for item in document.items] == [(1, "real")]
    assert "Design" not in document.sections


def test_nothing_in_a_four_backtick_fence_around_a_block_is_read():
    headings = (
        "### R7: example\n### Q7: example\n### C7: example\n### R 7\n"
        "## Design\n# Spec: example\n"
    )
    text = SPEC_FRONT + f"````\n```\n{headings}```\n{headings}````\n"
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert document.items == ()
    assert document.sections == {}
    assert document.title == ""


def test_headings_in_a_three_backtick_fence_are_text_the_title_too():
    text = SPEC_FRONT + (
        "```\n# Spec: example\n## Design\n### R7: example\n```\n# Spec: real\n"
    )
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert document.items == ()
    assert document.sections == {}
    assert document.title == "real"


@pytest.mark.parametrize("run", ["```", "~~~", "````"])
def test_what_follows_a_closed_fence_is_read(run):
    text = SPEC_FRONT + f"{run}\nx\n{run}\n# Spec: real\n## Design\n### R1: a\n"
    document, findings = documents.parse("intent/x/spec.md", text)
    assert findings == ()
    assert [item.title for item in document.items] == ["a"]
    assert list(document.sections) == ["Design"]
    assert document.title == "real"


def test_a_step_is_found_by_its_number_in_its_intents_own_plan():
    text = "---\nkind: plan\n---\n# Plan\n\n## Order of work\n\n### Step 1: Endpoint\n"
    plan, _ = documents.parse("intent/a/plan.md", text)
    own, _ = documents.parse("intent/a/tasks/t/plan.md", text)

    assert documents.step_of([own, plan], "a", "1") == (plan, plan.items[0])
    assert documents.step_of([plan], "a", "9") is None
    assert documents.step_of([plan], "b", "1") is None
    assert documents.step_of([own], "a", "1") is None
