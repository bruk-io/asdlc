"""The templates that ship with the package are documents the domain can read.

`io` hands a template's text over and `domain` parses it, so this is a test of
the two together and sits with the tests of the app layer.
"""

import pytest

from asdlc.domain import scaffold
from asdlc.domain.documents import Kind, parse
from asdlc.domain.lint import library
from asdlc.io import files


@pytest.mark.parametrize("kind", list(Kind))
def test_every_kind_has_a_template_that_ships_with_the_package(kind):
    text = files.template(kind)
    assert text.startswith(f"---\nkind: {kind}\n")


def test_a_template_is_a_document_once_its_frontmatter_is_filled():
    document, _ = parse("intent/claims/intent.md", files.template(Kind.INTENT))
    assert document.kind is Kind.INTENT


@pytest.mark.parametrize(
    ("kind", "path", "placeholders"),
    [
        (
            Kind.INTENT,
            "intent/claims/intent.md",
            [
                "<what is wanted, in a few words>",
                "<a question the spec must answer or carry forward>",
                "<who asked for this>",
            ],
        ),
        (
            Kind.SPEC,
            "intent/claims/spec.md",
            [
                "<the intent's title>",
                "<one thing that must be true, checkable yes or no>",
                "<the question, copied from the intent>",
                "<answered or carried>",
                "<something that could go wrong, or two policies that cannot both "
                "be met>",
                "<who decides>",
                "<each policy skill applied while writing this>",
            ],
        ),
        (
            Kind.PLAN,
            "intent/claims/plan.md",
            [
                "<the intent's or the task's title>",
                "<one piece of the work>",
                "<R1, R2>",
            ],
        ),
        (
            Kind.TASK,
            "intent/claims/tasks/01-a/task.md",
            [
                "<what gets built>",
                "<the number of the plan step this was cut from>",
                "<R1>",
                "<R2>",
                "<another task's folder name>",
                "<1, 2, 3, 5 or 8, by complexity, unknowns and risk>",
            ],
        ),
        (
            Kind.CLOSED,
            "intent/claims/closed.md",
            ["<the intent's title>", "<who asked for this>"],
        ),
    ],
)
def test_every_title_and_value_placeholder_of_a_template_is_reported(
    kind, path, placeholders
):
    _, findings = parse(path, files.template(kind))
    messages = [f.message for f in findings if f.rule == "placeholder"]
    assert len(messages) == len(placeholders)
    for message, placeholder in zip(messages, placeholders, strict=True):
        assert f"'{placeholder}'" in message


def test_the_closing_templates_placeholder_is_not_a_reason():
    text = scaffold.document(
        Kind.CLOSED, files.template(Kind.CLOSED), {"author": "a"}, "claims"
    )
    intent = "---\nkind: intent\nauthor: a\n---\n"
    _, findings = library(
        [("intent/claims/intent.md", intent), ("intent/claims/closed.md", text)]
    )
    assert [finding.rule for finding in findings] == ["why"]
