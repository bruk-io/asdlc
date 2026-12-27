---
kind: plan
---
# Plan: A push after a cd is judged in the checkout it pushes from

This plan follows the spec's design as revised in pull request 544.

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- tests/domain/test_shell.py
- tests/presentation/test_hook.py
- tests/test_cli.py

## Order of work

Both steps start from the code `push-behind-shell-syntax-seen` leaves, so that work is on `main` before this one is built. In `src/asdlc/domain/shell.py`, `push_folder` reads as before, and `push_folders(command: str) -> tuple[str, ...]` gives its answer together with the folders of a second reading. The second reading finds commands as `parts` does, gives every push with its own `git -C` and whether it is plain, and does not follow `cd`. When it finds one push and that push is plain, `push_folders` gives only what `push_folder` gives. `_guard_hook` judges each folder, and the guard's handler has no `if` filter.

### Step 1: Say where each push of the second reading runs

Groundwork for step 2, and the riskiest step. Only the second reading in `src/asdlc/domain/shell.py` changes. `push_folders` returns what it did, apart from a push the third point below makes readable, and `parts` and `push_folder` answer as before.

`read_pushes(command)` gives these pushes as `ReadPush` records, a lone plain one included, with the push's own `git -C` as `dash_c`. The names `Push` and `pushes` already belong to the record and the reading that hold each push's words, so tasks 02 and 03 take `ReadPush` where they say `Push`.

For each push the second reading gives, besides its own `git -C` and whether it is plain: `folder`, where it runs; `written`, the folder as the last `cd`, `pushd`, `popd` or `git -C` wrote it (`popd` itself, which names none); `unknown`, true when the folder cannot be worked out; `moved`, true when a `cd`, `pushd` or `popd` changed where it runs; and `at`, where its `push` word starts in the line as given, or nothing when that cannot be told.

- The folder is what the `cd`s before the push and then its own `git -C` add up to. A relative folder is taken from the one before it. A `cd` with no folder goes to `~`.
- It is unknown when it is written with `$` or a backquote, when it is `cd -`, and after `pushd` or `popd`. A relative folder after an unknown one is unknown too. A `cd` or `git -C` to a path that starts with `/` or `~` is known again.
- An unquoted `$(...)` or backquoted command after `cd` or `git -C`, spaces and operators included, stays one word, so `` git -C `git rev-parse --show-toplevel` push `` is a push with an unknown folder. The commands inside `$(...)` are still read, and what is inside backquotes is not read for pushes.
- A `cd` inside parentheses, a `$(...)`, a here-document given to a shell or the body of a function ends with it.
- A `cd` in any command of a pipeline moves nothing after the pipeline. A background `&` puts the folder back to what it was before the whole `&&` and `||` list it ends, so `cd x && ls & git push` runs where the line started and `cd x; ls & git push` in `x`. A `{ }` group, an `if` or a loop is one command of the pipeline or list it is in, whatever `;` and new lines it holds. A new line that follows `&&`, `||` or `|` ends nothing. `||`, `&>` and `2>&1` are neither a pipe nor a background `&`.

Tests in `tests/domain/test_shell.py`: `cd` followed by `&&`, `;` and a new line; a relative folder, `~`, `cd` alone and `git -C` after `cd`; each case of the two last points, among them `{ cd x; ls; } | cat; git push`, `{ cd x; ls; } & git push` and `f() { cd x; }; git push`, which all run where the line started; `at` for a push after `cd`, on a later line and in a here-document; and each unknown folder, with a later absolute `cd` that is known.

### Step 2: Judge each push where it runs, or refuse it
- delivers: R1, R2, R3, R4, R5

- In `src/asdlc/domain/shell.py`, `push_folders` returns one record for each thing the hook must look at: `folder`, `written`, `unknown`, and `judged`, false when the folder is only to be checked for R4.
  - A push of the second reading is judged, in its `folder`.
  - A plain push that is the only one found and was not moved is not judged from the second reading, as before. It is still given, with `judged` false, when it has its own `git -C`.
  - `push_folder`'s answer is judged, as before, unless the second reading has read every push it could stand for: every part that `push_folder`'s splitting reads as a push with that `-C`, not only the first, holds the `at` of a judged push of the second reading. Counting the pushes of the two readings is not enough (the spec's C7). `push_folder` still answers as before.
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON of R5, as `push_denial` does: the folder could not be worked out, it names `written`, and it asks for the push as a command of its own, `git -C <absolute path> push`.
- In `src/asdlc/cli.py`, `_guard_hook` first refuses the line with that message when a record is `unknown`, or `call.cwd / Path(folder).expanduser()` is not a folder, for every record the second reading gave (R4). `push_folder`'s answer alone is never refused for that. It then judges each `judged` record in `call.cwd / Path(folder).expanduser()`, so that `cd ~/clone && git push` is judged in the clone, and otherwise as it judges a folder before this step, with whatever that code then does for each one, such as asking whether the repository uses asdlc.

As built:

- The records are the `Push` records of `asdlc.domain.shell`, which the hook already read for each push's words, with `written`, `unknown`, `moved` and `judged` added. `push_folders` now gives them, and takes the place of `pushes`. `written` is "" for `push_folder`'s answer, which is how the hook knows not to refuse it for its folder.
- A push of the second reading stands for a part of `push_folder`'s splitting only when it has the same `-C` and its `at` is that part's own `push` word, so a later push in the part cannot stand in. A part that cannot be read as words, and looks like such a push, counts too, so `git commit -m "a` new line `git push"` keeps the answer.
- A line refused for a folder also says why a push of that folder does not say what it sends, when it does not. Other work added that refusal for `cd "$DIR" && git switch x; cd - && git push` after this plan, and both are true of the line.

Tests: `tests/domain/test_shell.py` for what `push_folders` returns, among it `cd x && git push` and `cd x && git commit -m "$(date)" && git push`, which give `x` alone; `(cd x && git push); cat <<'EOF' | bash` with `git push` on its own line in the body, which gives both `x` and the line's own folder; and `git commit -m "a` new line `git push"; cd x && git push`, which gives both `x` and the line's own folder; `tests/presentation/test_hook.py` for the words; and `tests/test_cli.py` with `guard_hook` for a `cd` into a second checkout, a line of two pushes where only the second is denied, a `cd` to a folder that is not there, a `cd` to a folder under `~` and `git -C "$DIR" push`.

## Risks

- A mistake in either step can let a push go unjudged where it is judged today, because `push_folder`'s answer is now dropped on some lines. Step 2 limits this by matching each push by its place, so a wrong `at` can drop the answer for a push the second reading did not read.
- A `cd` is taken to have run, so `cd x || git push` and `false && cd x; git push` are judged in `x` and no longer in the session's folder (C4).
- R4 refuses lines that run today, such as a clone, a `cd` into it and a push (C2), and `git -C "$DIR" push` on its own (C5). It refuses them from a repository that does not use asdlc too (C1).
- The guard still judges the branch checked out when the hook runs, not what the line pushes (C3).
- `env -C`, `git --git-dir`, `bash -c`, aliases, functions and scripts stay unread (C4).
- With a failed install, a push after a `cd` from outside an asdlc repository still goes through (C6).
- Other accepted work changes `_guard_hook` too: `guard-leaves-other-repositories-alone` and `guard-refuses-when-diff-fails`. Whichever is built second keeps the other's behaviour for every push judged.
- Task 01 of `push-behind-shell-syntax-seen` was not built when this was written. The names of its second reading are taken from its plan.

No step waits on an area of concern.

## Proof

- R1: `tests/domain/test_shell.py`, the `cd` cases of step 1 and `cd x && git push` giving `x` alone; `tests/test_cli.py`, a `cd` into a second checkout is denied for what that checkout holds. The push that `push_folder` finds and the shell runs: the cases that `push-behind-shell-syntax-seen` added for plain pushes, the five forms and here-documents expect the same folders.
- R2: `tests/domain/test_shell.py`, a `cd` in parentheses, a pipeline, a background job and a here-document given to a shell does not move a later push, and a push inside the parentheses runs where the `cd` led.
- R3: `tests/test_cli.py`, a line that changes folder with two pushes, of which only the second is denied, is refused.
- R4: `tests/domain/test_shell.py`, the unknown folders of step 1; `tests/test_cli.py`, a `cd` to a folder that is not there and `git -C "$DIR" push` are denied.
- R5: `tests/presentation/test_hook.py`, the reason holds the folder as written and `git -C <absolute path> push`.
- All of them: `just check` exits 0.
