---
kind: plan
---
# Plan: Take any COBOL system to a proven modern rebuild

## Files that change

- src/asdlc/domain/terminal.py (new)
- src/asdlc/domain/rebuild.py (new)
- src/asdlc/io/rebuild.py (new)
- src/asdlc/presentation/text.py
- src/asdlc/presentation/data.py
- src/asdlc/cli.py
- plugins/asdlc/skills/rebuilding-cobol/SKILL.md (new)
- plugins/asdlc/skills/rebuilding-cobol/briefs.md (new)
- plugins/asdlc/evals/map-a-cobol-system/case.yaml (new)
- plugins/asdlc/evals/map-a-cobol-system/scaffold.sh (new)
- plugins/asdlc/evals/a-fix-in-a-cobol-program/case.yaml (new)
- plugins/asdlc/evals/a-fix-in-a-cobol-program/scaffold.sh (new)
- examples/postage/ (new)
- tests/domain/test_terminal.py (new)
- tests/domain/test_rebuild.py (new)
- tests/io/test_rebuild.py (new)
- tests/presentation/test_text.py
- tests/test_rebuild.py (new)
- tests/test_evals.py
- README.md
- CLAUDE.md

## Order of work

### Step 1: The terminal, from bytes to screens
- delivers: R3

`src/asdlc/domain/terminal.py`: the names of keys and the bytes each types, a step split into keys, a key name that does not exist found, and the screens made by a program's output. Tried against another emulator outside the repository, with made-up output.

### Step 2: What a case is, and what a run of it shows
- delivers: R2, R5, R6, R10, R12, R13, R14

`src/asdlc/domain/rebuild.py`: the records, the readers, the comparison, the verdict, the count and the check, each with unit tests on plain data.

### Step 3: Running a program
- delivers: R3, R4

`src/asdlc/io/rebuild.py`: the case's folder, the printer's stand-in, the terminal and the batch job. Its tests run small shell and Python programs, one for each way of waiting.

### Step 4: The commands
- delivers: R1, R7, R8, R9, R11

`rebuild check`, `rebuild show` and `rebuild start` in `src/asdlc/cli.py`, worded in `presentation`.

### Step 5: The worked example
- delivers: R1, R10

`examples/postage/`: two made-up programs, their rebuild, documents, cases and recordings. One test judges the rebuild by the recordings, everywhere. One compiles the original and compares it live, and skips with a reason where there is no `cobc`.

### Step 6: The skill and the documents
- delivers: R15, R16, R17

`rebuilding-cobol` with its two eval cases, the README and `CLAUDE.md`.

## Risks

- Step 3 is the riskiest. A screen read before the program is done gives a difference that comes and goes. `--record` runs the original twice, and the tests run a program that is slow to answer.
- The emulator may lack something a program uses. A sequence it does not know is dropped, on both sides alike, so a wrong screen shows as a difference more often than it hides one.
- The skill's cases have not been run, as that spends money.

## Proof

- R1, R7, R8, R9, R11: `tests/test_rebuild.py`.
- R2, R5, R6, R10, R12, R13, R14: `tests/domain/test_rebuild.py`.
- R3: `tests/domain/test_terminal.py` and `tests/io/test_rebuild.py`.
- R4: `tests/io/test_rebuild.py`.
- R15, R16, R17: a person reads the skill. `just eval --tag rebuilding-cobol` runs its cases. It spends money, so a person decides whether to run it.
- All of it: `just check` exits zero.
