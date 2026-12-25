---
kind: spec
---
# Spec: A policy list or spec that is not UTF-8 ends in a Python traceback

## Requirements

The "list" is `.asdlc/policies.md`.

### R1: `asdlc policy list` given a list that is not UTF-8 reports it with its path and exits 1

It prints no policy and no traceback.

### R2: `asdlc document check` given a list that is not UTF-8 reports a finding on `.asdlc/policies.md` and exits 1

This holds with or without a slug. No name in a spec is judged against the list, as with any other list that cannot be read, and the documents are still checked otherwise.

### R3: `asdlc spec set` given a list that is not UTF-8 refuses with its path and exits 1

The spec is left byte for byte as it was.

### R4: `asdlc spec set` given an intent's `spec.md` that is not UTF-8 refuses with its path and exits 1

The spec is left byte for byte as it was.

### R5: The lint hook given a list that is not UTF-8 names it in its feedback, without a traceback

## Design

The list and the spec are read in three places in `src/asdlc/cli.py`: `policy_list`, `spec_set`, and `_checked`, which both `document check` and the lint hook call. They read through `read_text` and `read_exact` in `src/asdlc/io/files.py`, which decode and let the failure through.

- `src/asdlc/io/files.py` catches the decoding failure and hands back, as a plain value, that the file is there and is not UTF-8. It is told apart from "no file", which the callers read as no list or no spec. `io` decides nothing about it.
- `src/asdlc/domain/policies.py` takes that value. For the list, `policies` gives a `policy-list` finding, so `policy list`, `document check`, the hook and `spec set` report it the way they report any list that cannot be read. For the spec, `spec_set` returns a refusal. A spec that is already on `main` is still refused for that.
- `library_under_policies` in `src/asdlc/domain/lint.py` passes the value to `policies`.
- `src/asdlc/cli.py` passes what `io` read to `domain`.
- Files that are UTF-8 take the path they take today.

The refusals and the finding are unit tests in `tests/domain`. The read is a test in `tests/io`, and `tests/test_cli.py` runs the three commands and the hook on a file holding the byte `0xff`, checking that `spec set` leaves the spec's bytes unchanged.

Not changed here: a `.md` file under `intent/` that `asdlc document check` cannot read, which belongs to `unreadable-document-gives-a-finding`. That intent's spec leaves `asdlc spec set` and the list to this one. Both change `library_under_policies` and the reading behind `_checked`, so whichever is built second builds on the first. A list that cannot be read for a reason other than its encoding, such as permissions, is also not changed.

The tracebacks for the three commands are as the intent reports them. That the lint hook has the same one comes from reading the code and was not reproduced.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Files that are UTF-8 are read as they are today. | The design's last step: only a failure to decode changes what happens |

## Open questions from intent

### Q1: What exit status does a file that cannot be decoded give?
- answer: answered

From the requirements in force: `policies-in-specs.R3` has `asdlc policy list` exit 1 on a list that cannot be read, with `asdlc document check` reporting a finding, and `policies-in-specs.R5` has `asdlc spec set` exit 1 when the list cannot be read or the spec's frontmatter is malformed. A file that cannot be decoded is another such case, so it is 1 (R1 to R4). The lint hook's exit status is what it is today for a finding.

## Areas of concern

### C1: The intent does not name the lint hook, which reads the list too
- owner: Bruk Habtu

The intent names three commands. `asdlc hook run lint` reads the list through the same function as `document check`, after Claude writes a document. R5 covers it, which goes one step past the intent's list. I would keep it: the same change fixes both, and a hook is meant to say why and never fail silently. To hold to the three commands, drop R5.

Decided 2026-12-25 by an agent in the owner's place: keep R5, so the lint hook is covered too. Not taken: dropping R5 to hold to the three commands the intent names.
