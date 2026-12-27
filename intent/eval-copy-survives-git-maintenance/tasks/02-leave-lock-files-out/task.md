---
kind: task
step: 2
delivers: [R2, R3]
size: 3
---
# Task: Leave lock files in .git out of the file-by-file copies

## What to build

This is step 2 of the plan, and delivers R2 and R3.

`asdlc eval start` copies its copies file by file with `shutil.copytree`, in `copy_folder` and `restore_git` in `src/asdlc/io/evals.py`. A lock file in `.git` that vanishes between being listed and being copied makes the copy fail. Git keeps no history in a file ending in `.lock`, and a ref name cannot end in `.lock`.

Give both functions one `ignore` function for `shutil.copytree`. It leaves out a file whose name ends in `.lock` when the file is inside the source's `.git` folder. `copy_folder` copies a whole copy, so there it applies under `source / ".git"` only, and `uv.lock` in the work tree is still copied. `restore_git` copies `.git` alone, so there it applies everywhere. Catch no error from `copytree`.

Tests:

- `tests/io/test_eval_runs.py`: for each of `copy_folder` and `restore_git`, a `.git/objects/maintenance.lock` that is deleted after it is listed does not stop the copy. Force this by wrapping `os.scandir` to delete the file once it has listed its folder. On Python 3.15, `copytree` reads the listing as `with os.scandir(src) as itr: entries = list(itr)`, so what the wrapper returns has to work that way. A `uv.lock` outside `.git` is in the copy made by `copy_folder`.
- `tests/test_eval_start.py`: with the `replay` fixture, wrap `make_copy` so that after the real one returns, `os.mkfifo` puts a named pipe in the copy's `.git`, which `copytree` cannot copy.

## Done when

- For each of `copy_folder` and `restore_git`, a `.git/objects/maintenance.lock` that vanishes after it is listed does not stop the copy, and a test shows it.
- A `uv.lock` outside `.git` is in the copy made by `copy_folder`, and a test shows it.
- With a named pipe in the clean copy's `.git`, `eval start` exits non-zero and neither the checks nor the stand-in `claude` ran, and a test shows it.
- No error from `shutil.copytree` is caught.
- `just check` passes.
