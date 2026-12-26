"""The words of a refused merge."""

import json

import pytest

from asdlc.domain.guard import Cause, Ruling, Verdict
from asdlc.domain.merge import Act, Refusal, Why
from asdlc.presentation.hook import folder_denial, merge_denial, push_denial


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


def _reason(denied=(), unread=()):
    out = json.loads(push_denial(denied, unread))["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    assert out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


@pytest.mark.parametrize(
    ("cause", "why"),
    [
        (Cause("$BRANCH", False), "'$BRANCH' holds a variable or a command"),
        (Cause("git switch x", True), "'git switch x' comes before the push"),
    ],
)
def test_a_push_denial_says_why_a_push_does_not_say_and_what_to_run(cause, why):
    out = json.loads(push_denial((), (), (cause,)))["hookSpecificOutput"]

    reason = out["permissionDecisionReason"]
    assert out["permissionDecision"] == "deny"
    assert "the line does not say what the push sends" in reason
    assert why in reason
    assert "a command of its own with each branch written out" in reason


def test_a_push_denial_names_each_denied_branch_with_its_files():
    def files(*paths):
        return tuple(Ruling(path, Verdict.DENY, "not here") for path in paths)

    said = _reason((("spec/a", files("app.py", "b.py")), ("plan/b", files("c.py"))))

    first, second = said.split("\n\n")
    assert "'spec/a'" in first
    assert "- app.py: not here\n- b.py: not here" in first
    assert "'plan/b'" in second
    assert "- c.py: not here" in second


def test_a_failed_diff_names_what_was_sent_and_says_what_to_do():
    said = _reason(unread=(("typo", "could not work out: fatal: bad revision"),))

    assert "'typo' was not pushed" in said
    assert "its changes since main could not be read" in said
    assert "Make the branch or fetch the history first" in said
    assert "push as a command of its own" in said
    assert "fatal: bad revision" in said


def test_one_denial_holds_both_a_denied_branch_and_a_failed_diff():
    denied = (("spec/a", (Ruling("app.py", Verdict.DENY, "not here"),)),)
    said = _reason(denied, (("typo", "could not work out"),))

    assert "'spec/a'" in said
    assert "'typo'" in said


def test_a_folder_denial_names_the_folder_as_written_and_how_to_push():
    said = json.loads(folder_denial("$DIR/repo"))["hookSpecificOutput"]

    assert said["permissionDecision"] == "deny"
    assert "'$DIR/repo'" in said["permissionDecisionReason"]
    assert "`git -C <absolute path> push`" in said["permissionDecisionReason"]
