---
kind: task
step: 2
delivers: [R9, R10, R11, R12, R13]
depends: [01-closed-document]
size: 3
---
# Task: A closed intent, its tasks and its requirements read as closed

## What to build

Plan step 2. An intent is closed, to these readers, when the documents they are given hold a `Kind.CLOSED` one with its slug.

- `src/asdlc/domain/tasks.py`: add `Stage.CLOSED`, which `_stage` answers before any other, and `State.CLOSED`, which `tasks` gives each task that is not merged, ahead of in review, claimed, waiting and ready.
- `src/asdlc/domain/requirements.py`: every requirement of a closed intent has standing `retired`, unless something replaces it. `replaces`, `replaced_by`, `retired_by` and what the closed spec itself replaces and retires stay as they are.
- `src/asdlc/domain/build.py`: `refusal` answers that the intent is closed for a task in `State.CLOSED`, after the checks of the checkout, the worktrees and whether the task is on main, and before it looks at `resume`.
- `.claude/workflows/asdlc-loop.js`: add `closed` to the stages and the task states `STATE` accepts, never put a closed intent in `uncut`, and `skip` a resume asked for a closed task. `CLAUDE.md` says `asdlc-workflow-generator` writes this file and that it is regenerated, not hand-edited. Read `.claude/workflows/asdlc-workflow-generator.js` to see whether it needs the change too, and say in the pull request how the file was changed.

## Done when

- `just check` passes, and its output is in the pull request.
- An intent with a `closed.md` reads as `closed` in `intent list` and `intent show`, whatever its documents and tasks.
- Its waiting, ready, claimed and in review tasks read as `closed`, and its done ones as `done`.
- `task start`, with and without `--resume`, refuses a closed task, says its intent is closed and changes nothing.
- Its requirements read as `retired`, built ones included, and one already replaced as `replaced`.
- What its spec replaces and retires reads as it did before the closing.
- The lineage of a closed requirement that replaced another holds both.
- An intent with no `closed.md` reads as before.
- `asdlc-loop` accepts the `closed` stage and state, lists no closed intent as uncut and skips a resume of a closed task.
