---
kind: spec
---
# Spec: An interrupted eval run can be left running and its spend is not recorded

## Requirements

### R1: After `asdlc eval start` is ended by SIGINT, SIGTERM or SIGHUP, no program it started is still running

A program it started includes `claude`, a case's checks and git, and what each of those started in turn. C4 says how far the design reaches.

### R2: `asdlc eval start` ended by SIGINT, SIGTERM or SIGHUP exits 130 and starts no further run

### R3: A run whose program had started when the command was interrupted has exactly one line in the record

The line holds what every run's line holds, with a cost and a verdict. A run that is being judged is one of these. C1 and C2 ask what the cost and the verdict are.

### R4: An interrupted run whose program had printed its cost is recorded with that cost

### R5: An interrupted `asdlc eval start` without `--keep` leaves none of its copies under `/tmp`

### R6: With `--keep`, an interrupted `asdlc eval start` leaves its copies where they are

### R7: A run that ends by itself is recorded with the same fields and values as before this change

## Design

Today `src/asdlc/io/evals.py` starts each program in a session of its own and kills its process group in a `finally`. Nothing handles a signal, so SIGTERM and SIGHUP end the command without running any `finally`. SIGINT runs them, but `told` in `eval_start` (`src/asdlc/cli.py`) is never reached, so the run is not recorded.

**Signals (R1, R2).** `src/asdlc/io/evals.py` gains a context manager that `eval start` runs inside. It turns the first SIGINT, SIGTERM or SIGHUP into a `KeyboardInterrupt`, so the `finally` blocks already there run. `main` in `src/asdlc/cli.py` already ends that way with status 130. Further signals are ignored while the command cleans up, so that a second one cannot stop it half way. A signal that was already ignored when the command started stays ignored, so a run under `nohup` still outlives its terminal.

**Starting a program (R1, R3).** `run` holds a signal that arrives while it is starting a program until the program is inside the `try` that kills it. It tells its caller once the program is up, which is how `_replay` knows that a run had started.

**What it cost (R4).** `_replay` collects the lines the program prints through the function `run` already calls for each line. When `run` is interrupted, it kills the program, hands over the lines it had not yet read, and raises again. `ended` in `src/asdlc/domain/evals.py` then reads the cost from them, as it does for any run.

**Recording (R3, R7).** `src/asdlc/domain/evals.py` gains a function that gives the `Outcome` of an interrupted run from the case, the cost if one is known, the run's limit and the model. From the start of the program until the run's line is written, `eval start` catches the interrupt, writes that line with the same code as any other, and raises again. A run interrupted before its program started, such as while its checks run on the untouched copy, has spent nothing and gets no line. The runs not yet started get none either; `eval show` already counts them as not passed, through `asked`.

**Cleaning up (R1, R5, R6).** `_replay` makes its three copies inside its `try`, so an interrupt between them leaves none behind. The record is written and the copies are removed without depending on anything being printed: after SIGHUP, writing to the terminal can fail.

`README.md` says what an interrupted run leaves in the record.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A run that ends by itself is recorded as it is today. | R7. The line of an interrupted run is the only new one. |
| Interrupting still ends the command, and no further run starts. | R2. The interrupt is raised again once the run is recorded. |
| A run changes nothing in the person's checkout and pushes nothing. | `measuring-asdlc.R12`, which stays in force. The only write added to the checkout is a line of the record, which every run already makes. |

## Open questions from intent

### Q1: What cost is recorded for an interrupted run, whose real cost is not known?
- answer: carried

Carried to C1.

### Q2: What verdict does an interrupted run get, and does it count in the pass rate?
- answer: carried

Carried to C2.

### Q3: What is wanted when the command is killed in a way no program can act on, such as SIGKILL?
- answer: carried

Carried to C3.

## Areas of concern

### C1: The real cost of an interrupted run is often not known
- owner: Bruk Habtu

Proposed: record the run's limit, which is what `_replay` already records for a run that reports no cost. It overstates what was spent in most cases, and the record does not tell such a figure from a reported one.

### C2: The verdict of an interrupted run moves the pass rate
- owner: Bruk Habtu

Proposed: `failed`, with `interrupted` as the reason. No new verdict is needed, and it counts as not passed, as a run that did not happen does in `eval show`. The cost of this: `eval-pass-rate` in `measure list` counts each recorded line, so stopping a run by hand lowers it although the agent did nothing wrong. A verdict of its own would let both leave it out, at the price of changing how they count.

### C3: A kill that no program can act on still leaves the run alive and unrecorded
- owner: Bruk Habtu

After SIGKILL, or a loss of power, nothing in the command runs: `claude` can go on spending up to its limit, the run has no line and the copies stay. The requirements cover the three signals the intent's outcomes name and no more. Proposed: accept that. Covering it would take a second process that watches the first, or a line written before each run and completed after it, which would change the record R7 keeps as it is.

### C4: Killing a process group does not reach a program that left it
- owner: Bruk Habtu

R1 says no program is still running. The design kills each process group that `run` started, so a program that starts a session or a group of its own, such as a server a check or the agent puts in the background that way, survives. This was not tried, and whether `claude` starts its tools' commands in groups of their own is not known. The plan should try it first. Proposed, if it does not: accept the process group as the reach of R1 and say so in `README.md`. If it does, finding every descendant differs between macOS and Linux, and R1 needs a decision before it is planned.

### C5: A crash while a run is judged also drops its record
- owner: Bruk Habtu

The intent's problem names this, read from the code and not run, but its outcomes speak only of an interrupt, so no requirement covers it. Proposed: record it too, by catching any exception where the design catches the interrupt. It needs a reason in the line other than `interrupted`.
