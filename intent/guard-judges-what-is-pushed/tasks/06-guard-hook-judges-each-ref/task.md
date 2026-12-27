---
kind: task
step: 4
delivers: [R1, R2, R5, R8, R9]
depends: [01-say-when-a-diff-fails, 05-work-out-the-refs-sent]
size: 5
---
# Task: Have the hook before Claude's push judge every ref it can read

## What to build

The last of three parts of step 4 of `intent/guard-judges-what-is-pushed/plan.md`: the wiring into the hook before Claude's push. It is a 5 because it joins new git reads, the decision, the diffs and one combined refusal, on the path every push of an agent takes.

- In `src/asdlc/io/git.py`, add reads for what the words do not say: whether a name is a local branch or a tag, the local branches, the branches of a remote as its remote-tracking refs, and all the values of `remote.<name>.push`. `setting` already reads `push.default`, `remote.pushDefault`, `branch.<name>.pushRemote`, `branch.<name>.remote` and `branch.<name>.merge`.
- In `src/asdlc/cli.py`, `_guard_hook` reads those facts for each push of the line once the repository is known to use asdlc, makes the records with the function of task `05-work-out-the-refs-sent`, names them with that of task `02-decide-which-refs-are-judged`, takes the diff of each source with `changed_since`, and judges each. It writes one JSON object at most, so it gathers every denied branch and every failed diff of the line first.
- A push that only today's reading (`push_folder`) finds has no words. Judge the checked-out branch for it, as now. A line in which no reading finds a push stays unjudged.
- In `src/asdlc/presentation/hook.py`, `push_denial` names each denied branch with its files. A failed diff names what was sent, says that its changes since `main` could not be read, and says to make the branch or fetch the history first and then push as a command of its own.
- `README.md` says that the guard judges the branches a push sends, not the one checked out.

`--all` and `--mirror` judge every local branch, so an old local branch can refuse the whole push. That is what the spec asks (R1, R8).

## Done when

- `tests/test_cli.py`, with `guard_hook`, shows a push from another branch and one from a detached HEAD denied, naming the branch and files, and two denied branches in one push both named.
- `tests/test_cli.py` shows a deletion and a tag (`v1` and `v1:v1`) from a denied branch allowed.
- `tests/test_cli.py` shows `HEAD` and `@` with no `:` (with `-u`, with `push.default` as `upstream`, and on a detached HEAD), a push to another name and a dry run judged as the spec's R5 and R9 say, with `git push origin HEAD` and `git push -u origin HEAD` on a `spec/` branch that changes code denied.
- `tests/test_cli.py` shows a source git cannot resolve, and one with no merge base, refused with what was sent and what to do.
- The tests of the guard hook on `main` for a push of the checked-out branch pass with the same verdicts.
- `tests/io/test_git.py` covers the new reads and `tests/presentation/test_hook.py` the words of the denial.
- `README.md` says that the guard judges the branches a push sends.
