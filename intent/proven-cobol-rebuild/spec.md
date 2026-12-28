---
kind: spec
policies: []
---
# Spec: Take any COBOL system to a proven modern rebuild

## Requirements

### R1: `asdlc rebuild start` runs each case on the original and on the rebuild, each in a new folder of its own, and prints one line a case with its verdict

A verdict is `same`, `decided`, `different` or `broken`.

### R2: A case is `same` only when every screen, the way the program ended, every file it left, everything it printed and the dump of its records are equal

### R3: A case with `steps` types its keys into an 80 by 24 terminal one at a time, each once the program is waiting for it

A program that is computing, in a short timed wait, or not yet scheduled on a busy machine is not waiting for a key.

### R4: A case without `steps` is a batch job: it is given `input`, and what it writes to standard output and standard error is compared

### R5: A case the original does not finish, crashes in or cannot be set up for is `broken`, and never counts as the same

### R6: A difference is `decided` only when the case file names it, with why and by whom, and a named difference that is not seen makes the case `different`

### R7: `asdlc rebuild start` exits 1 unless every case is `same` or `decided`

### R8: `asdlc rebuild start --hidden <folder>` prints only a count of each verdict for each intent, and refuses a folder inside the repository

### R9: `asdlc rebuild start --record` keeps what the original did beside each case, and refuses a case that two runs of the original do not agree on

### R10: `asdlc rebuild start --from-record` judges by what was kept, without the original, and calls a case `broken` when it has changed since

### R11: `asdlc rebuild show <case>` prints the differences of one case, and with `--side` what one side did after each step

### R12: `asdlc rebuild check` reports each requirement in force, of an intent the settings list, that no case proves and no reason in the settings excuses

### R13: `asdlc rebuild check` reports a case that cannot be read, that proves nothing, or that names a requirement that does not exist or has ended

### R14: A key the settings or a case do not have is refused by name

A misspelt `records` would otherwise compare less without a word.

### R15: The skill `rebuilding-cobol` maps a system before any new code is written, and makes each package of it an intent whose spec holds the recovered rules, with each likely fault as an area of concern

### R16: The skill has the builders and a test keeper briefed apart, and the builders are not told where the hidden cases are

### R17: The skill has the keeper take the first score on a frozen copy, and show that the hidden cases catch small faults planted in a copy of the rebuild

## Design

What must be code is what has to give the same answer every time: running a program, reading its screens, comparing, counting, and checking that each requirement has a case. What needs judgement is a skill: mapping, recovering rules, seeing what looks like a fault, splitting and briefing. The rest asdlc has: intents, specs with areas of concern, plans, tasks, a person's merge as the gate, and `.asdlc/checks`, which `asdlc task stop` runs before a pull request is marked ready.

### Files in the repository of a rebuild

- `.asdlc/rebuild.toml`: the settings. `intents` (those held to R12), `ignore` (patterns of files not compared), `seconds` (the time a case has), `[old]` and `[new]`, and `[without_case]`, a reason for each requirement no case can prove. A side has `command`, and may have `setup`, `records` and `env`. The first three are command lines run with `sh -c` in the case's folder, as the lines of `.asdlc/checks` are. `setup` runs before the program, to turn the case's text into the files it keeps, and `records` after it, to print its data files as text.
- `.asdlc/rebuild/cases/<case>.toml`: `about`, `proves` (requirement ids), `program`, `date`, `start`, `steps` or `input`, `[files]`, and `[[decided]]`, each with `place`, `why` and `by`, and with `line` and `new` when it should match no more than that.
- `.asdlc/rebuild/cases/<case>.json`: what the original did, written by `--record`.
- `.asdlc/rebuild/cases/start/<name>/`: a prepared folder of files a case's `start` names.

A command line is given `ROOT`, the repository, and `PROGRAM`, the case's `program`. `date` reaches both sides as `COB_CURRENT_DATE`, which GnuCOBOL reads, so the rebuild reads it too.

### Code

- `src/asdlc/domain/terminal.py` (new): the keys a step types, and the screens that a program's output makes. A pure function from bytes to screens.
- `src/asdlc/domain/rebuild.py` (new): reads the settings, the cases and the recordings; decides whether a run can be judged, what differs, the verdict and the count; and the check.
- `src/asdlc/io/rebuild.py` (new): a case's folder, a stand-in for `lpr` and `lp` that keeps what is printed, and a program run in a terminal or as a batch job.
- `src/asdlc/presentation/text.py`, `data.py`, and `src/asdlc/cli.py`: the noun `rebuild` with `check`, `show` and `start`.
- `plugins/asdlc/skills/rebuilding-cobol/SKILL.md` (new), and an acting and a staying-out case under `plugins/asdlc/evals/`.
- `examples/postage/` (new): a made-up system of two small programs, its rebuild, its documents, cases and recordings.

### Knowing that a program waits for a key

On Linux, `/proc/<pid>/syscall` says which call a program sleeps in. It waits for a key when it, or the last program it started, sleeps in a read of the terminal or a poll with no time limit, has slept anew since the key was typed, and has written nothing more. `ncurses` polls for a moment after Escape, with a time limit, so that does not count until it has gone on for a while. Where there is no `/proc`, on macOS, silence for a quarter of a second counts, which is slower and less sure.

### The terminal

It is `TERM=xterm`, whose description offers `rep`, a character repeated by count. ncurses uses it for rules and blank fields, and an emulator that lacks it shows one character in place of many. Ours has it. Colours and other attributes are not kept.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Nothing from the system the method was proven on goes into asdlc: no source, copybook, file layout, message, screen, specification or test case. It is GPL version 2 only, and asdlc is MIT. | The code is written anew, and every example and test uses the made-up postage system or a few lines made up for the test. |
| click stays the only runtime dependency. | Q1: the emulator is our own, in `domain`. |
| A difference is never hidden. | R2, R5, R6, R14. `ignore` and `[without_case]` are in the settings, which a person reviews. |
| `just check` passes on a machine with no COBOL compiler. | The example is judged by its recordings (R10). The tests that compile COBOL skip there, and say why. |

## Open questions from intent

### Q1: How is the terminal's screen worked out without a third-party package?
- answer: answered

By a small emulator of our own. Decided 2026-12-27 by an agent in the owner's place. pyte would be a second runtime dependency and is LGPL. A dependency group is not in what an installed plugin gets. A package of our own would be one more thing to release for about 200 lines.

### Q2: Where are the hidden cases kept?
- answer: answered

In a folder outside the repository, which only the test keeper is told of. Decided 2026-12-27 by an agent in the owner's place: a folder inside it would be read by every builder's search.

### Q3: What stands in for the original where it cannot run?
- answer: answered

A recording of what it did, kept beside the case (R9, R10). It serves CI, and an original that runs only on a machine elsewhere.

## Areas of concern

### C1: The hidden folder is kept apart by not naming it, and by nothing stronger
- owner: Bruk Habtu

A builder that searched the whole disk would find it. Decided 2026-12-27 by an agent in the owner's place: accept this. `--hidden` prints counts alone, no output names a case, and a keeper can hold the folder on another machine.

### C2: Colour, highlighting and the cursor's place are not compared
- owner: Bruk Habtu

Two screens with the same characters read as the same. Decided 2026-12-27 by an agent in the owner's place: accept this for now, as a rebuild often changes how a screen looks, and say it in the README.

### C3: A rebuild with no text screens cannot be compared screen by screen
- owner: Bruk Habtu

A web page has no 80 by 24 screen. Decided 2026-12-27 by an agent in the owner's place: the rebuild keeps the old screens until it is proven, and a new front goes on top afterwards. Batch jobs and data files are compared in either case.

### C4: Only GnuCOBOL has been tried
- owner: Bruk Habtu

`date` reaches GnuCOBOL only, and CICS, IMS and DB2 programs do not run under it as they are. Decided 2026-12-27 by an agent in the owner's place: any original that starts from a command line and reads a terminal or standard input can be judged, and one that cannot is recorded by other means or left out, which the map says.

### C5: The feature freeze
- owner: Bruk Habtu

asdlc has been frozen since 2026-12-26. The owner chose this job, so the freeze does not hold it back.
