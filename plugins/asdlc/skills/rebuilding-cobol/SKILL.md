---
description: Takes a COBOL system to a modern rebuild that is proven to do the same - maps every program and file, recovers the rules as numbered requirements, records what looks like a fault for its owner to decide, splits the work into packages, and has the original and the rebuild run side by side by asdlc rebuild. Load this before mapping, reading for rules, specifying, splitting, rebuilding, porting, testing or advising on the replacement of a COBOL or other old terminal or batch system, even for one program of it. Without it Claude writes new code before the system is mapped, translates paragraph by paragraph, fixes old faults without saying so, tests the rebuild against its own reading in place of the original running, and lets those who build see the cases that score them.
allowed-tools: Bash(asdlc rebuild check *) Bash(asdlc rebuild show *) Bash(asdlc rebuild start *)
---

# Rebuilding a COBOL system

The original, compiled and running, is the judge. The rebuild is done when the same keys and the same files give the same screens, files, prints and records, on cases the builders never saw. Nobody's reading of the source counts as proof, yours included.

The documents are asdlc's, each accepted by a person's merge. Write each one with its own skill: `capturing-intent`, `generating-a-spec`, `generating-a-plan`, `generating-tasks`, `building-a-task`. This skill says what goes in them for a rebuild.

Always:

- The original's source is read-only, and stays so. So is the compiled original.
- Write no new code until the map is accepted. Work out which stage below the repository is at, do that one, and stop at the merge it ends with.
- What the original does is kept, faults included, until a person decides otherwise.
- Before anything of the original goes into the repository, find its licence. A rebuild written from its source may be bound by it. Say what you found, and raise it as an area of concern.

## 1. One intent for the system, and its map

One intent, `rebuild-<system>`, holds what is wanted and what must not break. Once it is on `main`, its spec holds the map. The spec's requirements are few: the packages do what the original does, and whatever the intent asks on top.

Compile the original before you map it, and run it. A program nobody can start is a finding, not a reason to guess. The map goes under `## Design`, in tables:

- **Programs.** Every one: its name, how it is reached (menu, called by, job), its lines, what it does in a sentence, the files it reads, the files it writes, what it prints, what it calls. Count the source files and account for each, with the dead ones listed as left out, and why.
- **Files.** Every data file: its organisation and key, its record layout and where that is declared, which programs write it.
- **Near-duplicates.** Programs that are one program with other settings. They are rebuilt as one.
- **Cannot work.** What crashes, loops or loses data in the original, with how you know: a run, not a reading.
- **Packages.** The split, by what shares files and rules, each small enough for one builder. Name the parts every package needs, such as records, dates, amounts and the screen: they come first, as a package of their own.

What looks like a fault anywhere in the system is an area of concern, as below.

Once the map is on `main`, start an intent for each package with `asdlc intent new <package> --parent rebuild-<system>`. When those are merged, the system's plan has a step for each, handed over with `- intent: <package>`, in the order they are built.

## 2. An intent and a spec for each package

Each package is a child intent. Its spec's requirements are the rules recovered from the source and checked by running the original.

- A requirement is what a user sees or a file holds, in plain words: when, how much, which message. It names no paragraph and no COBOL.
- Look where rules hide: the size of a field and what is lost above it, rounding, signs, what a blank or a zero means, the order things are written in, what is remembered between two visits, and what each key does in each field.
- **A likely fault** is behaviour that a person who knew of it might not want. Keep it in the requirement as it is, and add an area of concern: what the original does, an example with numbers, the requirement it is in, and "Keep or fix?". The owner is whoever owns the system. Never fix it yourself, and never leave it out because it seems small.

## 3. The settings and the first cases

`.asdlc/rebuild.toml` says how each side is run:

```toml
intents = [
    "payroll-hours",
]
ignore = ["*.tmp"]
seconds = 60

[old]
command = '"$ROOT/old/bin/$PROGRAM"'
setup = '"$ROOT/old/bin/load"'
records = '"$ROOT/old/bin/dump"'

[old.env]
COB_LIBRARY_PATH = "$ROOT/old/bin"

[new]
command = 'python3 -m payroll "$PROGRAM"'
records = "python3 -m payroll dump"

[new.env]
PYTHONPATH = "$ROOT/new"

[without_case]
"payroll-hours.R9" = "A person reads the help page."
```

The lines are run by `sh` in a new folder for each case. `ROOT` is the repository and `PROGRAM` is the case's. `setup` turns a case's text into the files that side keeps, and `records` prints that side's data files as text, in one form for both sides. Indexed files need both: write a small COBOL program for each. `ignore` a data file only when `records` prints all of it.

A case is `.asdlc/rebuild/cases/<case>.toml`:

```toml
about = "Overtime starts after 40 hours"
proves = ["payroll-hours.R2"]
program = "timesheet"
date = 2017-03-15
steps = ["1<ENTER>", "0041<ENTER>", "<F3>", "X<ENTER>"]

[files]
"staff.txt" = """
0001ADA
"""
```

`steps` are typed in a terminal of 80 by 24, and the screen is compared after each. A case without `steps` is a batch job, which reads `input`. `start` names a folder under `cases/start/` to copy files from. The rebuild reads `COB_CURRENT_DATE` for today's date when it is set, as the original does.

- Learn a program by running it: write a case, then `asdlc rebuild show <case> --side old`.
- End a case by leaving the program, unless what is kept when it is cut off is the point.
- Reach every menu choice, message and paragraph: wrong input, empty files, more rows than a page holds, amounts too big, negative ones, Escape at each question, and a second visit in one session.
- `asdlc rebuild start --record` keeps what the original did beside each case, after two runs that agree. With recordings, `--from-record` judges where the original cannot run. When two runs differ, find out why before going on.
- Add `asdlc rebuild check` and `asdlc rebuild start --from-record` to `.asdlc/checks`, so no task's pull request is ready until both pass. A builder adds the package to `intents` in the change that adds its cases.

A person's decision to differ goes in the case that shows it, never in the settings:

```toml
[[decided]]
place = "step 2"
line = 8
new = "Total due"
why = "The old heading was cut off."
by = "The payroll manager"
```

`start` then says `decided` and not `different`. Give `line` and `new`, so nothing else on that screen is let through, and change the requirement too.

## 4. Building

Read [briefs.md](briefs.md) and brief each builder and the test keeper from it. The two never share a brief.

- A builder writes what the business rule is, as pure functions with thin code around them for the screen and the files. No paragraph names, no emulated COBOL.
- Zero unexplained differences is the only pass. Never special-case a test, never edit a recording by hand, never widen `ignore` to be rid of a difference.
- Where the original hangs or crashes there is nothing to compare with: `start` says `broken` and counts the case apart. Match it up to that point, then do what the program was plainly meant to do, and list it as an area of concern: "meant, not proven".

## 5. The score

The test keeper writes the hidden cases from the specs and the running original, in a folder outside the repository, while the builders build.

1. **Freeze first.** When the builders say they are done, take a copy of that commit (`git worktree add --detach`) and score it before anything is fixed: `asdlc rebuild start --hidden <folder> --from-record --root <copy>`. A copy has no compiled original, so it is judged by what the keeper recorded. Keep that first score as it was, read-only, and report it with any later one.
2. **Measure the cases too.** The keeper plants small believable faults in another copy of the rebuild, one at a time: a limit off by one, a rounding turned round, a field cut a digit short, a message not cleared. The hidden cases have to catch every one. A fault they miss is a gap: write the case, and see whether the rebuild itself passes it.
3. **Report** the score of each intent as printed: same, decided, different and broken. Cases the original hangs or crashes in are never counted as matches. Say what no case reaches.

When a hidden case fails, tell the builder which requirement is not met and nothing of the case. Then a hidden case is replaced by a new one for the same rule, as the builder now knows of it.
