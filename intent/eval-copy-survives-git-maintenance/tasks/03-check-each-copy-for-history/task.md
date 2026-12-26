---
kind: task
step: 3
delivers: [R4]
size: 3
---
# Task: Stop when a copy lacks part of the history

## What to build

This is step 3 of the plan, and delivers R4.

`shutil.copytree` lists each folder only when it reaches it, so a file that moves during a copy, for instance in a repack or `git pack-refs`, can be absent from the copy with no error. Each copy that `copy_folder` and `restore_git` make is checked before anything else is done with it. History here is `HEAD`, every ref, and every object reachable from them.

The plan splits this across three layers, because `io` decides nothing in this repository. It differs in that from the spec's design, which has `copy_folder` and `restore_git` check each copy.

- `src/asdlc/io/evals.py`: add a function that reads a folder's history and returns plain values: what `git rev-parse HEAD` and `git for-each-ref` printed, each `None` when it failed. Add a second that says whether `git fsck --connectivity-only` succeeded there. Both use `_git`.
- `src/asdlc/domain/evals.py`: add a function that takes whether the copy passed `fsck`, the history of the folder copied from and the history of the copy, and returns why the copy is refused, or an empty string. It refuses when `fsck` failed, when either command failed in the copy, and when either printed something different from what it printed in the source. Both checks are needed: `fsck` finds a missing object, but it passes a copy that lost its only branch.
- `src/asdlc/cli.py`: in `_replay`, after each of `copy_folder(clean, untouched)`, `copy_folder(clean, ran)` and `restore_git(ran, clean)`, and before anything else is done with that copy, read, ask the domain, and on a refusal `raise _fail(<the reason>, FAILED)`. This is not a `refused` outcome, which `--threshold 0` would let exit 0. The `finally` of `_replay` still removes the copies, or keeps them with `--keep`.

When the third copy is refused, `claude` has already run, and the command ends before the run is written to `.asdlc/eval-results.jsonl`. The plan adds no record for this case.

Tests:

- `tests/domain/test_evals.py`: each reason for refusal, and a whole copy, on plain data.
- `tests/io/test_eval_runs.py`: on a real copy, the two new functions report a deleted object and a deleted `refs/heads/main`.
- `tests/test_eval_start.py`: wrap `shutil.copytree` so that after the real call it deletes `refs/heads/main` from the target, for the first, second and third copy in turn. On Python 3.15, `copytree` calls itself by that name for each subfolder, so the wrapper has to count only the outer calls. The ref is under `.git/` in the target of `copy_folder`, and directly in the target of `restore_git`.

## Done when

- A copy is refused when `fsck` fails in it, when `git rev-parse HEAD` or `git for-each-ref` fails in it, or when either prints something other than in the folder copied from, and domain tests show each case and a whole copy.
- On a real copy, the new `io` functions report a deleted object and a deleted `refs/heads/main`, and a test shows it.
- With the first, the second or the third copy damaged, `eval start` exits non-zero with the reason on stderr, and nothing runs or is checked in the damaged copy or after it, and tests show all three.
- `just check` passes.
