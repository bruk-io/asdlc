import dataclasses

import pytest

from asdlc.domain.review import (
    Check,
    Kind,
    Opened,
    State,
    blocked,
    find,
    items,
    latest,
    reviewed,
    sending_back,
    sent_back,
    unclear,
    unmerged,
)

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


def test_of_two_branches_of_one_name_the_repositorys_own_is_found():
    fork = dataclasses.replace(PULL, number=3, fork=True)
    found = items([fork, PULL, pull("plan/claims", 9)], {})

    assert find(found, "spec/claims").pull == PULL
    assert find(found[:1], "spec/claims").pull == fork
    assert find(found, "spec/other") is None


def test_the_comment_that_sends_an_item_back_is_read_as_one():
    body = sending_back("Say why.\n", "c1")

    assert body == "Say why.\n\nasdlc: sent back c1"
    assert sent_back("c1", [body])
    assert not sent_back("c2", [body])


ALONE = "--merged goes with neither --message nor --sent-back"


@pytest.mark.parametrize(
    ("message", "back", "merged", "commit", "reason"),
    [
        (
            *(None, False, False, None),
            "nothing to do: give --message, or --merged with --commit",
        ),
        (
            *(None, True, False, None),
            "an item is sent back with a reason: give it with --message",
        ),
        ("", False, False, None, "the message has nothing in it"),
        (" \n", True, False, None, "the message has nothing in it"),
        ("why", False, False, None, ""),
        ("why", True, False, None, ""),
        ("why", False, False, "c1", "--commit goes with --merged"),
        ("why", False, True, "c1", ALONE),
        (None, True, True, "c1", ALONE),
        (
            *(None, False, True, None),
            "an item is merged at the commit that was read: give it with --commit",
        ),
        (None, False, True, "c1", ""),
    ],
)
def test_what_cannot_be_asked_of_any_item_is_refused(
    message, back, merged, commit, reason
):
    assert unclear(message, back, merged, commit) == reason


def test_an_item_is_merged_only_as_it_was_read_and_when_nothing_blocks_it():
    assert unmerged("c1", "c1", ()) == ""
    assert unmerged("c2", "c1", ()) == "its branch has moved since c1, and is at c2"
    assert unmerged("c1", "c1", ("a", "b")) == "a, and b"


@pytest.mark.parametrize(
    ("draft", "clean", "checks", "reasons"),
    [
        (False, True, [("a", "success"), ("b", "skipped"), ("c", "neutral")], ()),
        (False, True, [], ()),
        (True, True, [], ("it is a draft",)),
        (False, False, [], ("it conflicts with main",)),
        (False, None, [], ("GitHub has not said yet whether it conflicts with main",)),
        (False, True, [("a", "failure")], ("the check 'a' ended as failure",)),
        (False, True, [("a", "cancelled")], ("the check 'a' ended as cancelled",)),
        (False, True, [("a", "")], ("the check 'a' has not finished",)),
        (
            *(True, False, [("a", "success"), ("b", "")]),
            (
                *("it is a draft", "it conflicts with main"),
                "the check 'b' has not finished",
            ),
        ),
    ],
)
def test_each_reason_an_item_cannot_be_merged_is_given(draft, clean, checks, reasons):
    assert blocked(draft, clean, [Check(*each) for each in checks]) == reasons


@pytest.mark.parametrize(
    ("runs", "ended"),
    [
        ([("a", "failure", 1, 1), ("a", "success", 2, 1)], "success"),
        ([("a", "success", 2, 1), ("a", "failure", 1, 1)], "success"),
        ([("a", "success", 1, 1), ("a", "failure", 2, 2)], "failure"),
        ([("a", "success", 1, 1), ("a", "", 0, 1)], ""),
        ([("a", "failure", 1, 1), ("a", "success", 1, 2)], "failure"),
        ([("a", "success", 1, 1), ("a", "failure", 1, 2)], "failure"),
    ],
)
def test_a_check_is_as_its_latest_run_left_it(runs, ended):
    assert latest(runs) == (Check("a", ended),)


def test_checks_of_other_names_are_each_given():
    runs = [("b", "failure", 1, 1), ("a", "success", 2, 1)]

    assert latest(runs) == (Check("a", "success"), Check("b", "failure"))
