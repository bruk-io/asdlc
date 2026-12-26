---
kind: task
step: 2
delivers: [R1, R2, R3, R4, R5]
depends: [01-say-where-each-push-runs, 02-end-a-cd-where-it-ends]
size: 5
---
# Task: Judge each push where it runs, or refuse it

## What to build

Step 2 of `intent/guard-ignores-cd/plan.md`. It uses the `folder`, `written`, `unknown`, `moved` and `at` of each push of the second reading, as `read_pushes` returns them, built by tasks `01-say-where-each-push-runs` and `02-end-a-cd-where-it-ends`. It is a 5 because it has several moving parts, the reader, the hook and the words of a refusal, and it is where `push_folder`'s answer can be dropped, so a mistake lets a push go unjudged.

- In `src/asdlc/domain/shell.py`, `push_folders` returns one record for each thing the hook must look at: `folder`, `written`, `unknown`, and `judged`, false when the folder is only to be checked for R4.
  - A push of the second reading is judged, in its `folder`.
  - A plain push that is the only one found and was not moved is not judged from the second reading, as before. It is still given, with `judged` false, when it has its own `git -C`.
  - `push_folder`'s answer is judged, as before, unless the second reading has read every push it could stand for: every part that `push_folder`'s splitting reads as a push with that `-C`, not only the first, holds the `at` of a judged push of the second reading. Counting the pushes of the two readings is not enough (the spec's C7). `push_folder` still answers as before.
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON of R5, as `push_denial` does: the folder could not be worked out, it names `written`, and it asks for the push as a command of its own, `git -C <absolute path> push`.
- In `src/asdlc/cli.py`, `_guard_hook` first refuses the line with that message when a record is `unknown`, or `call.cwd / Path(folder).expanduser()` is not a folder, for every record the second reading gave (R4). `push_folder`'s answer alone is never refused for that. It then judges each `judged` record in `call.cwd / Path(folder).expanduser()`, and otherwise as it judges a folder on `main` when this is built, asking `_uses_asdlc` for each one among the rest. The hook writes one JSON object at most.

Other accepted work changes `_guard_hook` too, among it `guard-refuses-when-diff-fails`. Keep what `main` does for every push judged.

## Done when

- `push_folders` returns the records above, and `_guard_hook` judges each `judged` one (R1, R2, R3).
- `tests/domain/test_shell.py` shows that `cd x && git push` and `cd x && git commit -m "$(date)" && git push` give `x` alone.
- The lines of the `push_folders` tests that `push-behind-shell-syntax-seen` added for plain pushes, the five forms and here-documents still give the same folders: those of each line's `judged` records, each taken once, are the ones its test expected before.
- Tests there show that `(cd x && git push); cat <<'EOF' | bash`, with `git push` on its own line in the body, gives both `x` and the line's own folder, and so does `git commit -m "a` new line `git push"; cd x && git push`.
- `tests/presentation/test_hook.py` shows the reason holds the folder as written and `git -C <absolute path> push` (R5).
- `tests/test_cli.py`, with `guard_hook`, shows a denial for a `cd` into a second checkout, and for a line that changes folder with two pushes of which only the second is denied (R1, R3).
- Tests there show a denial for a `cd` to a folder that is not there and for `git -C "$DIR" push` (R4).
- A test there shows that a `cd` to a folder under `~` is judged in that folder.
- The tests of the guard hook that were there before pass unchanged.
- `just check` exits 0.
