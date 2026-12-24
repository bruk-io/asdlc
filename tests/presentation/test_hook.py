"""The words of a refused merge."""

import json

import pytest

from asdlc.domain.merge import Act, Refusal, Why
from asdlc.presentation.hook import merge_denial


@pytest.mark.parametrize("why", list(Why))
def test_a_refusal_denies_and_says_why_and_how_to_be_allowed(why):
    out = json.loads(merge_denial(Refusal(Act.MERGE, why)))["hookSpecificOutput"]

    assert out["permissionDecision"] == "deny"
    assert str(Act.MERGE) in out["permissionDecisionReason"]
    said = out["permissionDecisionReason"]
    assert ("main agent" if why is Why.SUBAGENT else "/asdlc:allow-merge") in said
