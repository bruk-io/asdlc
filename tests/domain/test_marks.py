import pytest

from asdlc.domain.documents import parse
from asdlc.domain.marks import (
    Known,
    Sort,
    Target,
    file_pages,
    pulls_named,
    spans,
)

INTENT = "intent/claims/intent.md"
SPEC = "intent/claims/spec.md"
PLAN = "intent/claims/plan.md"
TASK = "intent/claims/tasks/02-panel/task.md"
OTHER = "intent/faster-claims/intent.md"
OTHER_SPEC = "intent/faster-claims/spec.md"

TEXTS = {
    INTENT: "---\nkind: intent\nauthor: a\n---\n# Intent: i\n### Q1: how fast?\n"
    "### Q2: for whom?\n",
    SPEC: "---\nkind: spec\n---\n# Spec: s\n### R1: one\n### R2: two\n"
    "### Q1: how fast?\n- answer: answered\n### C1: a risk\n- owner: Dana\n",
    PLAN: "---\nkind: plan\n---\n# Plan: p\n### Step 1: a\n### Step 2: b\n",
    TASK: "---\nkind: task\nstep: 2\ndelivers: [R2]\n---\n# Task: t\n",
    OTHER: "---\nkind: intent\nauthor: a\nparent: claims\n---\n# Intent: o\n",
    OTHER_SPEC: "---\nkind: spec\n---\n# Spec: o\n### R1: fast\n",
}
DOCUMENTS = [found for p, t in TEXTS.items() if (found := parse(p, t)[0])]
KNOWN = Known(
    DOCUMENTS,
    {"README.md": "page/README.md", "api/status.py": "page/api/status.py"},
    {12: "page/pull/12"},
)


def read(text: str, path: str = TASK, known: Known = KNOWN):
    """Give each span as the words it covers, its sort and its target."""
    return [
        (text[span.start : span.end], span.sort, span.target)
        for span in spans(path, text, known)
    ]


def linked(text: str, path: str = TASK):
    return [(words, target) for words, _, target in read(text, path) if target]


@pytest.mark.parametrize(
    ("heading", "sort"),
    [
        ("### R1: a title", Sort.REQUIREMENT_HEADING),
        ("### Q1: a title", Sort.QUESTION_HEADING),
        ("### C1: a title", Sort.CONCERN_HEADING),
        ("### Step 1: a title", Sort.STEP_HEADING),
    ],
)
def test_a_cited_heading_is_marked_and_its_own_id_is_no_mention(heading, sort):
    assert read(f"before\n{heading}\nafter", SPEC) == [(heading, sort, None)]


@pytest.mark.parametrize(
    "line",
    [
        "- replaces: gone",
        "- answer: carried",
        "- owner: Dana",
        "- delivers: nothing",
        "- intent: later",
    ],
)
def test_a_property_under_a_heading_is_marked(line):
    found = read(f"### Q9: a title\n\n{line}\n\n{line}", SPEC)

    assert found[1:] == [(line, Sort.PROPERTY, None)]


def test_the_frontmatter_is_marked_and_holds_the_mentions_in_it():
    front = "---\nkind: task\ndelivers: [R2]\ndepends: [02-panel]\n---"

    assert read(f"{front}\n# Task: t\n") == [
        (front, Sort.FRONTMATTER, None),
        ("R2", Sort.REQUIREMENT, Target(SPEC, "R2")),
        ("02-panel", Sort.TASK, Target(TASK)),
    ]


def test_a_document_that_is_all_frontmatter_or_has_none_is_read():
    front = "---\nkind: task\n---"

    assert read(front) == [(front, Sort.FRONTMATTER, None)]
    assert read("") == []


@pytest.mark.parametrize(
    ("words", "sort", "target"),
    [
        ("R2", Sort.REQUIREMENT, Target(SPEC, "R2")),
        ("claims.R2", Sort.REQUIREMENT, Target(SPEC, "R2")),
        ("faster-claims.R1", Sort.REQUIREMENT, Target(OTHER_SPEC, "R1")),
        ("Q2", Sort.QUESTION, Target(INTENT, "Q2")),
        ("claims.Q2", Sort.QUESTION, Target(INTENT, "Q2")),
        ("C1", Sort.CONCERN, Target(SPEC, "C1")),
        ("step 2", Sort.STEP, Target(PLAN, "Step 2")),
        ("Step 2", Sort.STEP, Target(PLAN, "Step 2")),
        ("faster-claims", Sort.INTENT, Target(OTHER)),
        ("claims/02-panel", Sort.TASK, Target(TASK)),
        ("task/claims/02-panel", Sort.TASK, Target(TASK)),
        ("02-panel", Sort.TASK, Target(TASK)),
        ("task 02", Sort.TASK, Target(TASK)),
        ("README.md", Sort.FILE, Target(url="page/README.md")),
        ("api/status.py", Sort.FILE, Target(url="page/api/status.py")),
        ("#12", Sort.PULL_REQUEST, Target(url="page/pull/12")),
        ("PR 12", Sort.PULL_REQUEST, Target(url="page/pull/12")),
        ("pull request #12", Sort.PULL_REQUEST, Target(url="page/pull/12")),
    ],
)
@pytest.mark.parametrize(
    "sentence", ["{}", "See {}.", "({}), and", "`{}`", "**{}**: so", "| {} |"]
)
def test_a_mention_is_a_link(words, sort, target, sentence):
    assert read(sentence.format(words)) == [(words, sort, target)]


@pytest.mark.parametrize(
    "words",
    [
        *("Q9", "C9", "gone.Q1", "step 9", "task 09", "09-gone", "claims/09-gone"),
        *("gone-intent", "api/gone.py", "status.py", "api/", "#99", "PR 99"),
    ],
)
def test_a_mention_of_what_does_not_exist_is_nothing(words):
    assert read(f"See `{words}` there") == []


@pytest.mark.parametrize("words", ["R9", "claims.R9", "gone.R1"])
def test_the_id_of_a_requirement_that_does_not_exist_is_marked_with_no_link(words):
    assert read(f"See {words}.") == [(words, Sort.REQUIREMENT, None)]


@pytest.mark.parametrize("words", ["xR2", "R2d", "R2-based", "R", "a#12", "#12b"])
def test_part_of_a_word_is_no_mention(words):
    assert read(f"See {words} there") == []


def test_an_intent_named_by_one_plain_word_is_linked_only_where_a_name_stands():
    assert linked("The claims are late, and `claims` is the intent") == [
        ("claims", Target(INTENT))
    ]
    assert linked("---\nparent: claims\n---\n") == [("claims", Target(INTENT))]
    assert linked("### Step 1: a\n- intent: claims\n", PLAN) == [
        ("claims", Target(INTENT))
    ]


def test_a_list_of_numbers_or_of_ids_has_a_link_for_each():
    steps = [("1", Target(PLAN, "Step 1")), ("2", Target(PLAN, "Step 2"))]
    assert linked("Steps 1, 2 and 9") == steps
    assert linked("steps 1 to 2") == steps
    assert (
        linked("R1-R2, R1/R2")
        == [
            ("R1", Target(SPEC, "R1")),
            ("R2", Target(SPEC, "R2")),
        ]
        * 2
    )


def test_a_question_goes_to_the_document_it_is_mentioned_in_first():
    assert linked("See Q1", SPEC) == [("Q1", Target(SPEC, "Q1"))]
    assert linked("See Q1", PLAN) == [("Q1", Target(INTENT, "Q1"))]


@pytest.mark.parametrize("fence", ["```", "~~~~", "  ```"])
def test_nothing_in_a_code_fence_is_marked_or_linked(fence):
    text = f"{fence}\n### R1: a\nR2, step 2, README.md and #12\n{fence.strip()}\nR2"
    found = [span for span in read(text) if span[1] is not Sort.REQUIREMENT_HEADING]

    assert found == [("R2", Sort.REQUIREMENT, Target(SPEC, "R2"))]
    assert pulls_named(text) == frozenset()


def test_nothing_inside_a_web_address_is_a_mention():
    assert read("[a](https://example.com/README.md#12) https://x.y/R2") == []


def test_a_span_counts_characters_and_one_that_holds_another_comes_first():
    text = "\U0001f600 caf\xe9\n### R1: as R2 says\n- replaces: faster-claims.R1\n"

    assert read(text, SPEC) == [
        ("### R1: as R2 says", Sort.REQUIREMENT_HEADING, None),
        ("R2", Sort.REQUIREMENT, Target(SPEC, "R2")),
        ("- replaces: faster-claims.R1", Sort.PROPERTY, None),
        ("faster-claims.R1", Sort.REQUIREMENT, Target(OTHER_SPEC, "R1")),
    ]


def test_the_pull_requests_a_text_names_are_given_there_or_not():
    assert pulls_named("PR 7, pull requests #8 and #9, and step 3") == {7, 8, 9}


def test_a_files_page_is_at_main_and_its_path_is_from_the_folder_that_is_read():
    paths = {"a b.md", "examples/x/c#.md"}

    assert file_pages("https://h/o/r", "", paths) == {
        "a b.md": "https://h/o/r/blob/main/a%20b.md",
        "examples/x/c#.md": "https://h/o/r/blob/main/examples/x/c%23.md",
    }
    assert file_pages("https://h/o/r", "examples/x/", paths) == {
        "c#.md": "https://h/o/r/blob/main/examples/x/c%23.md"
    }
