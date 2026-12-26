---
kind: task
step: 2
delivers: []
size: 2
---
# Task: Decide which refs a push sends are judged, and under which name

## What to build

Step 2 of `intent/guard-judges-what-is-pushed/plan.md`, which is groundwork for steps 3 and 4. Nothing calls it yet.

In `src/asdlc/domain/guard.py`, add a record of one ref a push sends: the source as written, the local branch it names or "", and the full destination ref, or "" for a deletion. Add a function that turns a tuple of these records into what to judge: for each, the name to judge under and what to take the diff of. It reads nothing: `domain` imports nothing from `io`.

- A deletion, and a destination outside `refs/heads`, give nothing (the spec's C2).
- A destination of `refs/heads/<name>` is judged as `<name>`.
- A destination of `refs/heads/main` is judged as the local branch sent, with `HEAD` and `@` standing for the checked-out one, and as `main` when what is sent names no local branch.

Each result is for `guard` in the same file, which does not change.

## Done when

- A function in `src/asdlc/domain/guard.py` turns a tuple of ref records into the name to judge under and what to diff, and `guard` is unchanged.
- `tests/domain/test_guard.py` shows nothing for a deletion, a tag and `refs/notes/commits`.
- `tests/domain/test_guard.py` shows the name for `work:spec/a` (`spec/a`), `spec/a:main` (`spec/a`), `HEAD:main` on a branch (that branch), `HEAD:main` on a detached HEAD (`main`) and a commit sent to `main` (`main`).
