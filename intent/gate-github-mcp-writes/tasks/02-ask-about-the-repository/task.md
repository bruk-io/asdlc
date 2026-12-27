---
kind: task
step: 2
delivers: []
size: 3
---
# Task: Ask GitHub whether the named repository uses asdlc

## What to build

Step 2 of the plan: groundwork for `asdlc hook run write` (step 3) and for the fallback in `run-gate` (step 4).

In `src/asdlc/io/github.py`, add a function that takes a folder, an owner and a repository name and gives yes, no or unknown: does the named repository's `main` hold `intent/`. `io` decides nothing about refusing. It runs the program `program` names, through `_run`, with GET requests only:

1. `api repos/<owner>/<repo>/contents/intent?ref=main`. A JSON array that holds at least one entry is yes. An object, which is a file named `intent`, is no.
2. When that fails with `HTTP 404` at the end of its error, `api repos/<owner>/<repo>/branches/main`. When this succeeds the answer is no, and otherwise unknown.
3. Any other failure, an answer that cannot be read, and a program that cannot be run are unknown.

An owner or repository name that holds anything but letters, digits, `-`, `_` and `.`, or that is `.` or `..`, is unknown, and nothing is run.

The stand-in `GH_STAND_IN` in `tests/conftest.py` answers only the calls asdlc makes today. Teach it these two, answered from files beside it, including a 404 and a failure.

## Done when

- `tests/io/test_github.py` covers yes, a file named `intent`, no, a repository whose `main` cannot be read, another failure and no program.
- A test shows that a name with a disallowed character, `.` or `..` gives unknown with no call made.
- The `gh` stand-in in `tests/conftest.py` answers both calls.
- `just check` passes.
