---
kind: plan
---
# Plan: Copying a repository for a replayed task survives git's own maintenance

## Files that change

- src/asdlc/io/evals.py
- src/asdlc/domain/evals.py
- src/asdlc/cli.py
- tests/io/test_eval_runs.py
- tests/domain/test_evals.py
- tests/test_eval_start.py

## Order of work

### Step 1: Turn automatic maintenance off in a copy
- delivers: R1

In `make_copy` in `src/asdlc/io/evals.py`, add `("config", "maintenance.auto", "false")` and `("config", "gc.auto", "0")` to `steps`, straight after `init` and before `fetch`. The settings are written to the copy's `.git/config`, which `copy_folder` and `restore_git` carry to the other copies. An environment variable would not do: `_environment` drops `GIT_CONFIG_COUNT` and `GIT_CONFIG_PARAMETERS`.

In `tests/io/test_eval_runs.py`, add a test that points `GIT_CONFIG_GLOBAL` at a file setting `maintenance.auto = true` and `gc.auto = 1`, and `GIT_TRACE2_EVENT` at a file, then calls `make_copy`. No `child_start` event in the trace has `maintenance` or `gc` in its `argv`.

### Step 2: Leave lock files in `.git` out of the file-by-file copies
- delivers: R2, R3

In `src/asdlc/io/evals.py`, give `copy_folder` and `restore_git` one `ignore` function for `shutil.copytree`. It leaves out a file whose name ends in `.lock` when the file is inside the source's `.git` folder. `copy_folder` copies a whole copy, so there it applies under `source / ".git"` only, and `uv.lock` in the work tree is still copied. `restore_git` copies `.git` alone, so there it applies everywhere. Catch no error from `copytree`.

Tests:

- `tests/io/test_eval_runs.py`: for each of `copy_folder` and `restore_git`, a `.git/objects/maintenance.lock` that is deleted after it is listed does not stop the copy. Force this by wrapping `os.scandir` to delete the file once it has listed its folder. A `uv.lock` outside `.git` is in the copy made by `copy_folder`.
- `tests/test_eval_start.py`: with the `replay` fixture, wrap `make_copy` so that after the real one returns, `os.mkfifo` puts a named pipe in the copy's `.git`, which `copytree` cannot copy. `eval start` exits non-zero, and neither the checks nor the stand-in `claude` ran.

### Step 3: Stop when a copy lacks part of the history
- delivers: R4

Three parts, one in each layer.

- `src/asdlc/io/evals.py`: add a function that reads a folder's history and returns plain values: what `git rev-parse HEAD` and `git for-each-ref` printed, each `None` when it failed. Add a second that says whether `git fsck --connectivity-only` succeeded there. Both use `_git`.
- `src/asdlc/domain/evals.py`: add a function that takes whether the copy passed `fsck`, the history of the folder copied from and the history of the copy, and returns why the copy is refused, or an empty string. It refuses when `fsck` failed, when either command failed in the copy, and when either printed something different from what it printed in the source.
- `src/asdlc/cli.py`: in `_replay`, after each of `copy_folder(clean, untouched)`, `copy_folder(clean, ran)` and `restore_git(ran, clean)`, and before anything else is done with that copy, read, ask the domain, and on a refusal `raise _fail(<the reason>, FAILED)`. This is not a `refused` outcome, which `--threshold 0` would let exit 0. The `finally` of `_replay` still removes the copies, or keeps them with `--keep`.

Tests:

- `tests/domain/test_evals.py`: each reason for refusal, and a whole copy, on plain data.
- `tests/io/test_eval_runs.py`: on a real copy, the two new functions report a deleted object and a deleted `refs/heads/main`.
- `tests/test_eval_start.py`: wrap `shutil.copytree` so that after the real call it deletes `refs/heads/main` from the target, for the first, second and third copy in turn. Each time `eval start` exits non-zero with the reason on stderr, and nothing runs or is checked in the damaged copy or after it.

## Risks

- **Step 3 is the riskiest.** A check that refuses a good copy stops every `eval start`. The tests in `tests/test_eval_start.py` that pass today run all three copies through it.
- **A paid run can go unrecorded.** When the third copy is refused, or `copytree` raises in it, `claude` has already run, and the command ends before `told` writes the run to `.asdlc/eval-results.jsonl`. The spec asks for the command to end with an error and says nothing about the record, so this plan does not add one. An error from `copytree` there does the same today.
- **C1:** nothing here shows that the other `eval start` failures under load are fixed, and no step claims it.
- **C2:** maintenance that something other than `asdlc` runs in a copy can still end a copy with an error.
- **C3:** a file that no ref or `HEAD` needs can be absent from a copy with no error.
- **Layers.** The spec's design has `copy_folder` and `restore_git` check each copy, and lists three files. `io` decides nothing in this repository, so this plan reads in `io`, decides in `domain` and acts in `cli.py`, which adds `src/asdlc/domain/evals.py` and two test files to that list.

## Proof

- **R1:** the trace test in `tests/io/test_eval_runs.py`.
- **R2:** the vanishing-lock tests in `tests/io/test_eval_runs.py`.
- **R3:** the named-pipe test in `tests/test_eval_start.py`.
- **R4:** the refusal tests in `tests/domain/test_evals.py`, the real-copy test in `tests/io/test_eval_runs.py` and the damaged-copy tests in `tests/test_eval_start.py`.

`just check` passes.
