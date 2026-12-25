---
kind: intent
author: asdlc-loop
---
# Intent: A check that cannot run passes the 'checks already pass' gate to a paid eval run

## Problem

Before `asdlc eval start` runs a model, it runs a case's checks on an untouched copy and refuses the case if they pass. A check that cannot run at all counts the same as a check that fails, so the case is not refused and the run that costs money goes ahead.

Calling the function that runs the checks (`_failing` in `src/asdlc/cli.py`) on b49325c, with the check `jsut test`, gave "`jsut test` exited 127: sh: jsut: command not found", which is read as "the checks do not pass". From reading the code, a check that times out is read the same way. `asdlc eval start` itself was not run.

It takes a mistyped or missing tool in a case that a person was meant to review.

The judgements of a run (refused, failed, passed) are also made in `cli.py`, while this repository's `CLAUDE.md` puts decisions in `domain`.

## Proposed outcome

- A case with a check whose program does not exist is refused before any model runs, and the reason names the check.
- A case whose check cannot finish on the untouched copy does not go on to a paid run.

## Affected users and systems

People who run `asdlc eval start`, and who pay for the runs.

## Constraints

- A case whose check fails on the untouched copy because the run has yet to do the work is still run, including a check that invokes a script the run is meant to create (which exits 127 untouched).

## Open questions

### Q1: How is a check that cannot run told apart from one that fails because the work is not done yet?
