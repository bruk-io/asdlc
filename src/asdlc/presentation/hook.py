"""What asdlc hands to the two things that run hooks: Claude Code and git."""

import json
from collections.abc import Sequence

from asdlc.domain.documents import Finding
from asdlc.domain.guard import Cause, Ruling
from asdlc.domain.merge import GRANT_COMMAND, Refusal, Why

GIT_HOOKS = ("pre-push",)
_MARK = "# written by asdlc hook new"


def push_denial(
    denied: Sequence[tuple[str, Sequence[Ruling]]],
    unread: Sequence[tuple[str, str]],
    causes: Sequence[Cause] = (),
) -> str:
    """Give the JSON that refuses a push and tells Claude why.

    `denied` is each branch with the files it may not change. `unread` is each
    thing sent whose changes could not be read, with what went wrong. `causes`
    is why each push that does not say what it sends does not.
    """
    refused = [
        "\n".join(
            [
                f"asdlc guard: the branch '{branch}' changes files it may not, so "
                "it was not pushed.",
                *(f"- {ruling.path}: {ruling.reason}" for ruling in rulings),
            ]
        )
        for branch, rulings in denied
    ]
    refused += [
        f"asdlc guard: '{sent}' was not pushed, because its changes since main "
        "could not be read. Make the branch or fetch the history first, then push "
        f"as a command of its own.\nasdlc {why}"
        for sent, why in unread
    ]
    refused += [_unsaid(cause) for cause in causes]
    return _deny("\n\n".join(refused))


def folder_denial(written: str, causes: Sequence[Cause] = ()) -> str:
    """Give the JSON that refuses a push whose folder could not be worked out.

    `written` is the folder as the line has it. `causes` is why such a push does
    not say what it sends either, when it does not.
    """
    refused = [
        "asdlc guard: the folder this push runs in could not be worked out from "
        f"'{written}', so it was not pushed. Push as a command of its own, "
        "`git -C <absolute path> push`."
    ]
    refused += [_unsaid(cause) for cause in causes]
    return _deny("\n\n".join(refused))


def _deny(reason: str) -> str:
    """Give the JSON that denies a tool call for `reason`."""
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def _unsaid(cause: Cause) -> str:
    """Say that a line does not say what a push sends, why, and what to run."""
    if cause.switch:
        why = (
            f"'{cause.name}' comes before the push and can change what is checked out."
        )
    else:
        why = f"'{cause.name}' holds a variable or a command substitution."
    return (
        "asdlc guard: the line does not say what the push sends, so it was not "
        f"pushed. {why} Push as a command of its own with each branch written out, "
        "such as `git push origin <branch>`."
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
    return _deny(reason)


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
# Before a push: does each branch sent change only what its documents on main
# allow? The same check runs on the pull request, where it cannot be skipped.
if ! command -v asdlc >/dev/null 2>&1; then
    echo "asdlc is not on your PATH, so the push was not checked." >&2
    echo "Install it: uv tool install git+https://github.com/bruk-io/asdlc" >&2
    exit 0
fi
exec asdlc hook run pre-push
"""


def ours(script: str) -> bool:
    """Say whether a hook file is one asdlc wrote, and so may replace."""
    return _MARK in script
