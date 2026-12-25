---
kind: task
step: 1
delivers: [R1, R2]
size: 3
---
# Task: The policy list is read and asdlc policy list prints it

## What to build

Step 1 of the plan. Terms are the spec's: a declared policy is one listed in `.asdlc/policies.md`, retired or not, and a policy in use is a declared one that is not retired.

- `src/asdlc/domain/policies.py` (new): a frozen `Policy` record (`name`, `owner`, `retired`), the path `.asdlc/policies.md`, and a function that takes the file's text, or None, and returns the policies and the findings. It imports nothing outside `domain`.
- The file holds one table with the columns Skill, Owner and Retired, in that order, as the spec's R1 shows. Retired is empty or `yes`. A missing file, or a header with no rows, declares none.
- Findings have the rule `policy-list` and cover every case in R3: not exactly one table with that header and its rule of dashes, a row with no name or no owner, a name that is neither `<skill>` nor `<plugin>:<skill>`, a Retired cell that is neither empty nor `yes`, and a name listed twice. Do not build the header check on `table_rows` in `src/asdlc/domain/documents.py`, which drops the header.
- `src/asdlc/cli.py`: a `policy` group with `list`, using the `universal` decorator and `output.listing` as `requirement_list` does, reading the file with `files.read_text(options.root / ...)`. It prints the policies in use in the file's order. With findings, it says what is wrong on stderr and exits 1.
- Wording: a line of name, tab, owner in `src/asdlc/presentation/text.py`, and the `--json` object (`name`, `owner`) in `src/asdlc/presentation/data.py`.
- `README.md`: add `asdlc policy list` to the command table.

## Done when

- `tests/domain/test_policies.py` shows that the table of R1 gives its two policies, names of both forms and a retired one, and that no file, or a header with no rows, gives none.
- `tests/domain/test_policies.py` has one case for each way in R3 that the list cannot be read.
- `tests/test_cli.py` shows `policy list` printing name, tab, owner in the file's order without the retired one, `--json` an array of `name` and `owner`, `-q` names alone, and nothing (`[]` with `--json`) with none in use, exit 0.
- `policy list` on a list that cannot be read exits 1.
- `just check` passes.
