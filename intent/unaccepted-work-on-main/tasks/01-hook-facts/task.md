---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Try what Claude Code does not document, and read the new hook fields

## What to build

Step 1 of the plan, whole. With a throwaway plugin outside the repository whose hooks append their input to a file, run Claude Code and record the four things the step lists. Then add to `src/asdlc/io/hook.py` readers for the session id, the agent id and the command name, tested in `tests/io/test_hook.py` on the recorded inputs, with the findings in those tests' docstrings. Recorded inputs carry no local path or account detail: the repository is public.

Stop, and build nothing further from this plan, if a scheduled prompt counts as typed, if a subagent cannot be told from the main agent, or if a hook does not fire in a Workflow agent.

It is a 5 for its unknowns: the design rests on what it finds. It is not split, because the readers are written from the recorded inputs.

## Done when

- `just check` passes, and its output is in the pull request.
- Each of the four things the plan's step 1 lists is answered in a docstring in `tests/io/test_hook.py`, or said there to be untried and why.
- The three readers have tests on inputs shaped as recorded.
