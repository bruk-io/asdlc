---
kind: plan
---
# Plan: The guard in task stop misses a document whose name is not ASCII

## Files that change

- src/asdlc/io/git.py
- tests/io/test_git.py
- tests/test_cli.py
- tests/test_task_stop.py

## Order of work

### Step 1: The changed files and the documents on a ref are read by NUL-separated names
- delivers: R1, R2, R3, R4, R6

In `src/asdlc/io/git.py`, add a private function that splits the bytes git prints with `-z` on NUL, drops the empty field at the end, and decodes each name as UTF-8 with `errors="replace"`. It gives a name that is all ASCII and holds a character below 0x20, DEL (0x7f), a double quote or a backslash wrapped in double quotes, so that it does not start with `intent/`, as git's quoting does today. Every other name is given as it is. Put the quoting of one name in a function of its own, which step 2 uses too.

`changed_since` runs `git diff --name-only --no-renames -z <ref>...<branch>` and `documents_on` runs `git ls-tree -r --name-only -z <ref> -- intent`. Both read bytes, through `subprocess.run` without `text=True` and not through `_git`, pass the output to that function, and go on giving nothing when git exits non-zero. `documents_on` takes the same quoted form, so a name on `main` and the same name in a branch's changes are still the same text, and `documents_on` no longer splits a name at a space. The signatures do not change, so `src/asdlc/cli.py` and `src/asdlc/domain/guard.py` do not change.

In `tests/io/test_git.py`, on a real repository:

- `changed_since` and `documents_on` give `intent/claims/noté.md`, a name with a space, and `intent/claims/noté"x.md` as they are.
- Both give a name that is not UTF-8 with its `intent/` prefix and U+FFFD for the byte. Put it in the index with `git update-index --add --cacheinfo` and a `\udcff` in the name, as `test_changes_leave_out_a_path_that_is_not_utf_8` does, since not every file system can hold one.
- ASCII names under `intent/` that hold a double quote, a backslash, a newline and DEL (0x7f) come wrapped in double quotes from both.

In `tests/test_cli.py`, the first two tests commit `intent/claims/tasks/01-endpoint/task.md` on `main` and then work on `task/claims/01-endpoint`. Today's code then allows both changed files, so `branch check` exits 0 and the hook does not deny. Without that `task.md`, `rule` denies every path on the branch and the tests pass without the fix.

- `branch check` on that branch, which changes `intent/claims/noté.md` along with code, prints a `deny` line for that path and exits 1.
- `hook run guard`, through `guard_hook`, denies a push of the same branch, and its reason names `intent/claims/noté.md`.
- On an `archive/` branch that removes a document with a non-ASCII name that is on `main`, `branch check` prints a `mark` line for it and exits 0.

In `tests/test_task_stop.py`, from the `started` fixture, a commit that changes `intent/claims/noté.md` along with code makes `task stop` exit 1 with the guard's refusal.

### Step 2: The commits of a range are read by NUL-separated names
- delivers: R5, R6

In `src/asdlc/io/git.py`, `commits` runs `git log` with `--reverse --topo-order --no-merges --no-renames --name-only -z` and `--format=%x00%H%x1f%s`, without `core.quotePath=false`, and reads bytes. Split the whole output on NUL. With git 2.56 an empty field comes before each commit's `<id>\x1f<subject>` field, the names follow one to a field, and the first name has a newline in front of it. A name is never empty, so an empty field marks the next commit and no character in a name can split a record. Take off that one newline and no more, since a name may start with one. Decode each field with replacement and give each name through the quoting function of step 1. It returns what it returns today: `(id, subject, names)`, oldest first, and nothing when git fails.

`read_start` and `_faults` in `src/asdlc/cli.py` call it and do not change. `faults` in `src/asdlc/domain/build.py` then judges a non-ASCII name as an ASCII one.

In `tests/io/test_git.py`: a name that is not UTF-8 is given with U+FFFD; ASCII names that hold a double quote, a backslash or a control character, among them `\x1e` and a newline, come in double quotes and split no record; an empty commit between two others has no names. The existing test of `commits` with `api/café one.py` still passes.

### Step 3: The other names `task stop` reads are decoded with replacement
- delivers: R5

In `src/asdlc/io/git.py`, each of these reads bytes and decodes with `errors="replace"`:

- `document_texts_at`: the `ls-tree -r -z` listing. It already reads each text by its object id through `_texts`, so a replaced name keeps its text, and the text is decoded as it is today.
- `uncommitted`: what `git status --porcelain -z` prints, and its stderr.
- `conflicts`: what `git diff --name-only --diff-filter=U` prints.
- `merge`: run git with `capture_output=True` and without `text=True`. It returns only whether git exited 0, so what git prints is never decoded.

In `tests/io/test_git.py`, with a name that is not UTF-8 put in the index: `document_texts_at` gives the document with its text; `uncommitted` lists a staged entry that has no file; `conflicts` lists an entry put at stages 1, 2 and 3 with `git update-index --index-info`; `merge` of two branches that add the same name with different text gives False and raises nothing. On macOS the file system refuses such a name during the merge, and git 2.56 prints the raw bytes of the name on stderr.

In `tests/test_task_stop.py`, from the `started` fixture, the task branch's commit adds code and a document under `intent/claims/` whose name is not UTF-8, by `update-index --add --cacheinfo`. Mark the entry with `git update-index --skip-worktree`, so `git status` does not report a file that was never written. `task stop` exits 1 with the guard's refusal, and `ran_without_traceback` passes.

## Risks

- The riskiest step is 2. It changes how one commit's record is told from the next, and `faults` and the `left` commits of `read_start` depend on it. The layout of `git log -z --name-only` was looked at with git 2.56 only, and the tests of `commits` are what would show another git laying it out differently.
- R6 rests on the quoted form. A reader that gave such a name unquoted would refuse changes that are allowed today. C1 is that the guard therefore goes on missing a document whose ASCII name git quotes. The spec records it as decided on 2026-12-25 by an agent in the owner's place, to keep the spec as written, and this plan follows that.
- Two names that are not UTF-8 can decode to the same text, and the guard then judges them as one, as the spec's design says.
- The intent `guard-refuses-when-diff-fails` also changes `changed_since`, and `guard-judges-what-is-pushed` bears on what the push hook reads. Neither has a plan on `main` today. Whichever is built second is built on the first.

## Proof

| Requirement | Check |
|---|---|
| R1 | The `task stop` test with `intent/claims/noté.md` in `tests/test_task_stop.py`: exit 1 with the guard's refusal. |
| R2 | The `branch check` test with a non-ASCII name in `tests/test_cli.py`, with the task's `task.md` on `main`: a `deny` line for `intent/claims/noté.md` and exit 1. |
| R3 | The `hook run guard` test with a non-ASCII name in `tests/test_cli.py`, with the task's `task.md` on `main`: the push is denied, and the reason names `intent/claims/noté.md`. |
| R4 | The `archive/` branch test in `tests/test_cli.py`: a `mark` line and exit 0. |
| R5 | The tests of `changed_since`, `documents_on`, `commits`, `document_texts_at`, `uncommitted`, `conflicts` and `merge` with a name that is not UTF-8 in `tests/io/test_git.py`, and the `task stop` test with such a name in `tests/test_task_stop.py`. `branch check` and the push hook read names only through `changed_since`, `documents_on` and `paths_held`, which already replaces what does not decode. |
| R6 | The tests of quoted ASCII names in `tests/io/test_git.py`, and `just check` passing with no existing test changed. |
