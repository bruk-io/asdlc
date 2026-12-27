---
kind: intent
author: asdlc-loop
---
# Intent: An interrupted eval run can be left running and its spend is not recorded

## Problem

An eval run spends money. When `asdlc eval start` is interrupted, the run can be left alive and still able to spend, and what it spent is not recorded.

What was reproduced:

- With `io.evals.run` called directly on a child running `sleep 20`, the child was still running, with parent process 1, after SIGHUP and after SIGTERM to the parent. Nothing in `src` handles signals, and the run starts in a session of its own, so a terminal hangup does not reach it.
- With the real command in a throwaway repository and a stand-in for `claude` set through `asdlc.claude`, SIGINT during the run made it exit 130, and `.asdlc/eval-results.jsonl` was never created.

The reproduction was run at commit 202700b.

By reading the code only: after SIGHUP or SIGTERM the run is not recorded either, and the copies under `/tmp` stay. A crash while a run is being judged would also drop its record. Neither was run through the command.

Spend is still capped by the run's budget limit, and no further case starts. The one-hour time limit on the run is lost.

Accepted requirement R14 of `measuring-asdlc` says each run is recorded on the machine with its cost.

## Proposed outcome

- After `asdlc eval start` is ended by SIGINT, SIGTERM or SIGHUP, no program it started is still running.
- A run that had started when the command was interrupted is in the record.
- An interrupted command leaves no copy under `/tmp`, unless copies were asked to be kept.

## Affected users and systems

People who run evals, and pay for them. `asdlc eval start` and the record of runs.

## Constraints

- A run that ends by itself is recorded as it is today.
- Interrupting still ends the command, and no further run starts.
- A run changes nothing in the person's checkout and pushes nothing.

## Open questions

### Q1: What cost is recorded for an interrupted run, whose real cost is not known?

### Q2: What verdict does an interrupted run get, and does it count in the pass rate?

### Q3: What is wanted when the command is killed in a way no program can act on, such as SIGKILL?
