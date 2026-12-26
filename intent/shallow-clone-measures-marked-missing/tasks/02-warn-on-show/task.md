---
kind: task
step: 2
delivers: [R5]
depends: [01-mark-six-missing]
size: 1
---
# Task: Say on stderr from measure show that the clone is shallow

## What to build

Step 2 of the plan. In `src/asdlc/cli.py`, `measure_show` prints a measure's reason only through `_note`, which needs `-v`. When `measure.missing` is the `SHALLOW` constant that the task `01-mark-six-missing` adds to `src/asdlc/domain/measures.py`, print it with `click.echo(text.warning(...), err=True)` whether or not `-v` is given, naming the indicator. Every other reason stays behind `-v`, and stdout stays empty.

Extend the shallow-clone command test that task adds to `tests/test_cli.py` to run `measure show` without `-v` and read stderr.

## Done when

- In a shallow clone, `asdlc measure show repeated-mistakes` without `-v` says on stderr that the clone is shallow, and names the indicator.
- It prints nothing on stdout.
- A measure with no value for another reason still says why only with `-v`.
- A command test in `tests/test_cli.py` reads that stderr.
- `just check` passes.
