import dataclasses

import pytest

from asdlc.domain.review import Kind, Opened, State, items, reviewed, sent_back

PULL = Opened("spec/claims", 7, "link", False, "Spec: a", "main", "c1", False)


def pull(branch: str, number: int = 7, base: str = "main") -> Opened:
    return dataclasses.replace(PULL, branch=branch, number=number, base=base)


@pytest.mark.parametrize("kind", list(Kind))
def test_a_pull_request_that_adds_documents_is_an_item(kind):
    [item] = items([pull(f"{kind}/claims")], {})

    assert (item.kind, item.intent, item.state) == (kind, "claims", State.WAITING)


@pytest.mark.parametrize(
    "branch",
    [
        *("task/claims/01-a", "change/claims", "main", "spec", "spec/"),
        *("spec/claims/more", "specs/claims", "fix-the-spec"),
    ],
)
def test_a_pull_request_on_any_other_branch_is_no_item(branch):
    assert reviewed([pull(branch)]) == ()


def test_a_pull_request_against_another_branch_is_no_item():
    assert reviewed([pull("spec/claims", base="next")]) == ()


def test_the_items_are_listed_oldest_first():
    found = items([pull("plan/b", 9), pull("spec/a", 3)], {})

    assert [item.pull.number for item in found] == [3, 9]


def test_an_item_reads_as_sent_back_until_its_branch_has_a_new_commit():
    comments = {7: ["Say who it is for.\n\nasdlc: sent back c1"]}
    newer = dataclasses.replace(PULL, commit="c2")

    assert [i.state for i in items([PULL], comments)] == [State.SENT_BACK]
    assert [i.state for i in items([newer], comments)] == [State.WAITING]


@pytest.mark.parametrize(
    ("comment", "expected"),
    [
        ("asdlc: sent back c1", True),
        ("why\r\n\r\nasdlc: sent back c1\r\n", True),
        ("asdlc: sent back c1\nbut it is fine now", False),
        ("I wrote asdlc: sent back c1", False),
        ("> asdlc: sent back c1", False),
        ("asdlc: sent back c12", False),
        ("asdlc: sent back", False),
        ("", False),
    ],
)
def test_only_a_comments_last_line_sends_an_item_back(comment, expected):
    assert sent_back("c1", ["first", comment, "last"]) is expected
