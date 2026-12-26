---
kind: task
step: 1
delivers: []
depends: [01-say-where-each-push-runs]
size: 5
---
# Task: End a cd where the shell ends it

## What to build

The rest of step 1 of `intent/guard-ignores-cd/plan.md`: what a `cd` does not move. It builds on the `folder`, `written`, `unknown` and `moved` that task `01-say-where-each-push-runs` gives each push of the second reading, as `read_pushes` returns them in `Push` records (`src/asdlc/domain/shell.py`, as `main` has it). It is a 5 because it follows the shell's scoping through several constructs that nest, and a mistake later judges a push in the wrong checkout.

- A `cd` inside parentheses, a `$(...)`, a here-document given to a shell or the body of a function ends with it. A push inside the same one runs where the `cd` led.
- A `cd` in any command of a pipeline moves nothing after the pipeline.
- A background `&` puts the folder back to what it was before the whole `&&` and `||` list it ends, so `cd x && ls & git push` runs where the line started and `cd x; ls & git push` in `x`.
- A `{ }` group, an `if` or a loop is one command of the pipeline or list it is in, whatever `;` and new lines it holds.
- A new line that follows `&&`, `||` or `|` ends nothing.
- `||`, `&>` and `2>&1` are neither a pipe nor a background `&`.

A `cd` is otherwise taken to have run, as in `cd x || git push` (the spec's C4). `parts` and `push_folder` answer as before.

## Done when

- `tests/domain/test_shell.py` shows, through `read_pushes`, a case for each of the six points above.
- Tests show that `{ cd x; ls; } | cat; git push`, `{ cd x; ls; } & git push` and `f() { cd x; }; git push` all run where the line started.
- Tests show that a push inside parentheses runs where the `cd` inside them led.
- The tests that were there before pass unchanged.
- `just check` exits 0.
