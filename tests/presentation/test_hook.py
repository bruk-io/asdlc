"""The words of a refused merge."""

import json

import pytest

from asdlc.domain.merge import Act, Refusal, Why
from asdlc.presentation.hook import (
    commit_and_push_denial,
    merge_denial,
    unjudged_denial,
)


@pytest.mark.parametrize("why", list(Why))
def test_a_refusal_denies_and_says_why_and_how_to_be_allowed(why):
    out = json.loads(merge_denial(Refusal(Act.MERGE, why)))["hookSpecificOutput"]

    assert out["permissionDecision"] == "deny"
    assert str(Act.MERGE) in out["permissionDecisionReason"]
    said = out["permissionDecisionReason"]
    assert ("main agent" if why is Why.SUBAGENT else "/asdlc:allow-merge") in said
    assert "could not find out" not in said


@pytest.mark.parametrize("why", list(Why))
def test_a_refusal_for_an_unknown_repository_also_says_it_was_not_looked_up(why):
    refused = Refusal(Act.PUSH, why)
    known = json.loads(merge_denial(refused))["hookSpecificOutput"]
    out = json.loads(merge_denial(refused, unknown=True))["hookSpecificOutput"]

    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"] == (
        known["permissionDecisionReason"]
        + " asdlc could not find out whether the repository uses it."
    )


def test_a_branch_that_could_not_be_judged_is_denied_with_the_reason():
    out = json.loads(
        unjudged_denial("could not work out the change: fatal: no merge base")
    )

    assert out == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "asdlc guard: the branch was not pushed, because asdlc "
                "could not work out the change: fatal: no merge base"
            ),
        }
    }


@pytest.mark.parametrize(
    ("unknown", "push"),
    [(False, "`git push`"), (True, "`git -C <absolute path> push`")],
)
def test_a_commit_before_a_push_is_denied_with_how_to_push(unknown, push):
    out = json.loads(commit_and_push_denial(unknown))["hookSpecificOutput"]

    assert out["permissionDecision"] == "deny"
    reason = out["permissionDecisionReason"]
    assert f"Commit first, then run {push} as a command of its own." in reason
    assert ("which folder" in reason) is unknown
