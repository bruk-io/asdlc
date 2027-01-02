"""The `--json` shapes: a field renamed or dropped is seen here."""

from asdlc.domain.documents import parse
from asdlc.domain.evals import Case, Outcome, Result, Suite
from asdlc.domain.marks import Sort, Span, Target
from asdlc.domain.measures import Change
from asdlc.domain.review import (
    Check,
    Comment,
    Item,
    Kind,
    Opened,
    Opening,
    Proposed,
    State,
)
from asdlc.presentation import data


def test_the_shape_of_a_change():
    found = data.change(Change("claims", 2.0, 100, "task"))

    assert found == {"what": "claims", "number": 2.0, "when": 100}


def test_the_shape_of_a_case():
    case = Case("c", "do", "abc", ("t",), ("a",), "def", ("g",), ("ls",))

    assert data.case(case) == {
        "name": "c",
        "from": "abc",
        "prompt": "do",
        "checks": ["t"],
        "may_change": ["a"],
        "graded_at": "def",
        "grading": ["g"],
        "allow": ["ls"],
    }


def test_the_shape_of_an_outcome():
    found = data.outcome(Outcome("c", Result.FAILED, 1.5, "why", "m"))

    assert found == {
        "case": "c",
        "verdict": "failed",
        "cost": 1.5,
        "why": "why",
        "model": "m",
    }


def test_the_shape_of_a_suite():
    found = data.suite(Suite(5.0, 1, 2, 0.5, ("m",), ("p",)))

    assert found == {
        "at": 5.0,
        "passed": 1,
        "asked": 2,
        "rate": 0.5,
        "cost": 0.5,
        "models": ["m"],
        "plugin_versions": ["p"],
    }


def test_the_shapes_of_what_task_start_and_stop_made():
    assert data.started("task/a/t", "url") == {
        "branch": "task/a/t",
        "pull_request": "url",
    }
    assert data.stopped("url", "draft") == {"pull_request": "url", "outcome": "draft"}


def test_the_shape_of_an_item():
    pull = Opened("spec/claims", 7, "link", False, "Spec: a", "main", "c1", True)

    assert data.item(Item(pull, Kind.SPEC, "claims", State.SENT_BACK)) == {
        "branch": "spec/claims",
        "kind": "spec",
        "intent": "claims",
        "title": "Spec: a",
        "state": "sent back",
        "commit": "c1",
        "draft": False,
        "fork": True,
        "number": 7,
        "pull_request": "link",
    }


def test_the_shape_of_a_document_with_its_marks_and_links():
    path, text = "intent/claims/tasks/01-a/task.md", "# Task: the title\n"
    document, _ = parse(path, text)
    assert document is not None
    link = Span(2, 6, Sort.REQUIREMENT, Target("intent/claims/spec.md", "R1"))

    found = data.document_in_full(document, text, [Span(0, 1, Sort.PROPERTY), link])

    assert found == {
        "path": path,
        "kind": "task",
        "intent": "claims",
        "task": "01-a",
        "title": "the title",
        "text": text,
        "spans": [
            {"start": 0, "end": 1, "kind": "property", "target": None},
            {
                "start": 2,
                "end": 6,
                "kind": "requirement",
                "target": {
                    "document": "intent/claims/spec.md",
                    "heading": "R1",
                    "url": None,
                },
            },
        ],
    }


def test_the_shape_of_an_item_in_full_adds_to_that_of_an_item():
    document, findings = parse("intent/claims/spec.md", "# Spec: a")
    assert document is not None
    pull = Opened("spec/claims", 7, "link", False, "Spec: a", "main", "c1", False)
    item = Item(pull, Kind.SPEC, "claims", State.WAITING)
    opening = Opening(
        item=item,
        documents=(Proposed(document, "# Spec: a", (), "@@ hunk"),),
        others=("app.py",),
        findings=findings[:1],
        checks=(Check("ci", "failure"), Check("slow", "")),
        comments=(Comment("dana", 9, "why", "link"),),
        blocked=("a reason",),
    )

    whole = data.document_in_full(document, "# Spec: a", ())
    assert data.opening(opening) == data.item(item) | {
        "blocked": ["a reason"],
        "documents": [whole | {"change": "@@ hunk"}],
        "other_files": ["app.py"],
        "findings": [data.finding(findings[0])],
        "checks": [
            {"name": "ci", "conclusion": "failure"},
            {"name": "slow", "conclusion": None},
        ],
        "comments": [{"author": "dana", "when": 9, "text": "why", "link": "link"}],
    }
