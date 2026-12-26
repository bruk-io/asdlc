---
kind: task
step: 3
delivers: [R2, R3, R5]
depends: [01-read-a-write-call, 02-ask-about-the-repository]
size: 3
---
# Task: Add asdlc hook run write

## What to build

Step 3 of the plan: the hook that judges a write. It uses the reader and the branch function from `01-read-a-write-call`, and the question about the repository from `02-ask-about-the-repository`.

In `src/asdlc/cli.py`, add `_write_hook` and `"write"` in `_HOOKS`, and name it in the docstring of `hook_run`. It reads the call with the reader in `src/asdlc/io/hook.py`. It stops with no output when there is no call or the branch is not `main`. It then reads the grant with `grants.held` and asks `refusal((Act.PUSH,), granted, call.agent)`, as `_merge_hook` does. When nothing is refused it stops, so a granted main agent starts no `gh`. Otherwise it asks the question in `src/asdlc/io/github.py`, from the call's `cwd`. A no lets the call through. A yes and an unknown print the denial. The session's own repository plays no part.

In `src/asdlc/presentation/hook.py`, `merge_denial` takes a flag for an unknown answer, and with it also says that asdlc could not find out whether the repository uses it. Without the flag its text does not change.

The hook is not registered in `hooks.json` here: that is step 5.

The spec's C1 records that an unknown refuses.

## Done when

- `tests/test_cli.py`, with the `gh` stand-in: a yes is refused for `main` and for no branch, with the reason and what to ask the person.
- An unknown is refused and the reason says the repository could not be looked up.
- A no, and a branch other than `main`, print nothing.
- After `hook run grant`, the main agent's write to `main` prints nothing and makes no `gh` call.
- A subagent is refused in a granted session.
- `tests/presentation/test_hook.py` covers both wordings of `merge_denial`.
- `just check` passes.
