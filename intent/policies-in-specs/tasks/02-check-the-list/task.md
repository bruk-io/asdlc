---
kind: task
step: 2
delivers: [R3, R14, R15]
depends: [01-policy-list]
size: 3
---
# Task: asdlc document check judges the list and the names in specs

## What to build

Step 2 of the plan, on top of task 01, which adds `src/asdlc/domain/policies.py`.

- `src/asdlc/domain/lint.py`: give `library` and `lint` two optional arguments, the declared policies and the names of the repository's skills. With neither given, nothing is checked. An empty list of declared policies makes every name in a spec's `policies` a finding (rule `policy`, on the spec). A retired policy stays declared. A policy in use with no `:` in its name and no repository skill of that name is a finding on `.asdlc/policies.md` (rule `policy-skill`). Neither is checked when the list cannot be read, and the `policy-list` findings are reported.
- `src/asdlc/io/files.py`: a function that gives the names of the folders under `.claude/skills/` that hold a `SKILL.md`.
- `src/asdlc/cli.py`: only `document_check` and `_lint_hook` read the list and pass it on. `_library` also serves `intent list`, `intent show` and the `requirement` commands, so give `document_check` its own read, or give `_library` an argument only `document_check` sets. Both narrow their findings to `intent/<slug>/`: keep those on `.asdlc/policies.md` as well. The other callers of `library` pass nothing.
- In the same change, add `examples/claims/.asdlc/policies.md`, declaring `pii-in-logs`, and `examples/claims/.claude/skills/pii-in-logs/SKILL.md`. The example's `claims-status` spec names that policy, so `just check` fails without them.
- `README.md`: rewrite the `policies` paragraph. A policy is what `.asdlc/policies.md` lists, lint checks the names, a plugin's skill is checked against the list only (the spec's C2), a policy is retired in the list and not removed (C4), and a repository that already has names in its specs has to list them.

## Done when

- `tests/domain/test_lint.py` shows an undeclared name found and a retired one not found.
- `tests/domain/test_lint.py` shows a repository skill in use with no `SKILL.md` found.
- `tests/test_cli.py` shows `document check`, with and without a slug, reporting a list that cannot be read.
- `tests/test_cli.py` shows `document check` and `hook run lint` finding an undeclared name, and `document check <slug>` reporting a `policy-skill` finding.
- `uv run asdlc document check --root examples/claims` prints nothing.
- The `policies` paragraph of `README.md` says what is listed above.
- `just check` passes.
