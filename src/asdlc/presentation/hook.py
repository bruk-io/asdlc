"""What asdlc hands to the two things that run hooks: Claude Code and git."""

import json
from collections.abc import Sequence

from asdlc.domain.documents import Finding
from asdlc.domain.guard import Ruling
from asdlc.domain.merge import GRANT_COMMAND, Refusal, Why

GIT_HOOKS = ("pre-push",)
_MARK = "# written by asdlc hook new"


def push_denial(branch: str, denied: Sequence[Ruling]) -> str:
    """Give the JSON that refuses a push and tells Claude which files, and why."""
    lines = [f"- {ruling.path}: {ruling.reason}" for ruling in denied]
    reason = (
        f"asdlc guard: the branch '{branch}' changes files it may not, so it was "
        "not pushed.\n" + "\n".join(lines)
    )
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def unjudged_denial(reason: str) -> str:
    """Give the JSON that refuses a push of a branch that could not be judged."""
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    f"asdlc guard: the branch was not pushed, because asdlc {reason}"
                ),
            }
        }
    )


def commit_and_push_denial(unknown_folder: bool) -> str:
    """Give the JSON that refuses a line which may commit and then pushes.

    It says how to push so that the push can be judged. `unknown_folder` says that
    the folder pushed from could not be worked out, so the push has to name it.
    """
    why = (
        "this line runs a command that can make a commit before it pushes, and the "
        "guard runs before the line does, so it cannot judge that commit"
    )
    push = "git push"
    if unknown_folder:
        why += ". Nor can it work out which folder the line pushes from"
        push = "git -C <absolute path> push"
    reason = (
        f"asdlc guard: refused, because {why}. Commit first, then run `{push}` as a "
        "command of its own."
    )
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def merge_denial(refused: Refusal, unknown: bool = False) -> str:
    """Give the JSON that refuses a merge or a push to main, and what to do instead.

    `unknown` says that the repository the call names could not be looked up, so
    it is refused without knowing that it uses asdlc.
    """
    ask = {
        Why.NO_GRANT: (
            "A person has not allowed it in this session. Ask them to type "
            f"/{GRANT_COMMAND}, or to do it themselves."
        ),
        Why.SUBAGENT: (
            "A grant covers the session's main agent only, and you are a "
            "subagent. Report back and leave it to the main agent."
        ),
        Why.TYPED_ONLY: (
            f"Only a person typing /{GRANT_COMMAND} records a grant. Ask them to "
            "type it in the session."
        ),
    }[refused.why]
    reason = f"asdlc: refused, because this command {refused.act}. {ask}"
    if unknown:
        reason += " asdlc could not find out whether the repository uses it."
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def lint_feedback(found: Sequence[Finding]) -> str:
    """Give the JSON that tells Claude what is wrong with the document it just wrote.

    Empty when nothing is wrong, so a clean edit costs the model nothing to read.
    """
    if not found:
        return ""
    lines = [f"- {f.path}: [{f.rule}] {f.message}" for f in found]
    context = (
        "asdlc lint: the document you just wrote has findings. Fix them before "
        "going on.\n" + "\n".join(lines)
    )
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": context,
            }
        }
    )


def git_hook(name: str) -> str:
    """Give the script git runs for one of its hooks."""
    assert name in GIT_HOOKS
    return f"""#!/bin/sh
{_MARK} {name}
# Before a push: does this branch change only what its documents on main allow?
# The same check runs on the pull request, where it cannot be skipped.
if ! command -v asdlc >/dev/null 2>&1; then
    echo "asdlc is not on your PATH, so the push was not checked." >&2
    echo "Install it: uv tool install git+https://github.com/bruk-io/asdlc" >&2
    exit 0
fi
asdlc branch check
status=$?
# 4 with no main: there is nothing to judge the branch against, so let it push.
if [ "$status" -eq 4 ] &&
    ! git rev-parse --verify --quiet origin/main >/dev/null &&
    ! git rev-parse --verify --quiet main >/dev/null; then
    exit 0
fi
exit "$status"
"""


def ours(script: str) -> bool:
    """Say whether a hook file is one asdlc wrote, and so may replace."""
    return _MARK in script
