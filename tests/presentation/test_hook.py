"""The words of a refused merge."""

import json

import pytest

from asdlc.domain.merge import Act, Refusal, Why
from asdlc.presentation.hook import merge_denial, unjudged_denial


@pytest.mark.parametrize("why", list(Why))
def test_a_refusal_denies_and_says_why_and_how_to_be_allowed(why):
    out = json.loads(merge_denial(Refusal(Act.MERGE, why)))["hookSpecificOutput"]

    assert out["permissionDecision"] == "deny"
    assert str(Act.MERGE) in out["permissionDecisionReason"]
    said = out["permissionDecisionReason"]
    assert ("main agent" if why is Why.SUBAGENT else "/asdlc:allow-merge") in said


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
