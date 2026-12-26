---
kind: spec
---
# Spec: The gate takes many seconds on a long line of here-documents

## Requirements

### R1: The merge gate and the push guard each answer a long line of here-documents in under 2 seconds

The line is 200,000 characters of `<<a`, once with each on a line of its own and once all run together. The time is that of the whole hook command, `asdlc hook run merge` or `asdlc hook run guard`, its start included, on the machine the figures under Design were taken on. The bound is this spec's reading of "about a second", and C1 asks for it to be confirmed.

### R2: The merge gate and the push guard each answer a long line heavy in backticks in under 2 seconds

The line is 200,000 characters, once of backticks alone and once of `` `a` `` repeated. The time is measured as in R1.

### R3: Each gate hook answers every command as it does today

No command that is refused today is let through, and none that is let through today is refused.

## Design

Timed on `main` at `ec8469e` on 2026-12-26, on an Apple M3 Ultra, each hook command given the line on stdin with this repository as the folder:

| Line of 200,000 characters | merge | guard |
|---|---|---|
| `<<a`, one to a line | 29.8 s | 0.6 s |
| `<<a`, run together | 0.5 s | 2.1 s |
| backticks alone | 10.2 s | 4.2 s |
| `` `a` `` repeated | 6.8 s | 4.0 s |

A profile of the readings in `src/asdlc/domain/shell.py` shows where the time goes. All the changes are in that file.

- **A here-document with no closing line.** `_as_read` calls `_past_bodies`, which searches the rest of the command once for each delimiter. With 50,000 of them that never close, nearly all of the time is in that search. The closing lines are instead indexed once for a command, and each delimiter is looked up in the index. What counts as a closing line stays as it is: the word alone on a line, with any spaces and tabs around it.
- **A very long word.** `_commands`, `push_folder` and `_read_every` split with `shlex`, which builds a word one character at a time. One word of 200,000 characters took 0.6 s to split and one of 400,000 took 2.0 s. Those callers are instead given their words by a splitter in the same file that takes a run of ordinary characters at once. It must give the words `shlex` gives with the same settings, and fail where `shlex` fails.
- **A word copied again for each piece added to it.** `_read_word` builds a word with `text = text + ...`, which copies the word so far each time, so its time grows with the square of the word's length. A line of backticks alone is one such word: `push_folders` took 0.13 s, 1.3 s and 4.1 s on 50,000, 100,000 and 200,000 backticks. `_read_double_quoted` and `_delimiter` build their words the same way. All three instead collect a word without repeated concatenation, such as by keeping its pieces in a list and joining them when the word is needed.
- **Several passes over every character.** The readings also go through a line one character at a time. Where a case of R1 or R2 is still over its bound after the three changes above, runs of characters that mean nothing to a reading are taken in one step. A line of backticks alone has no such run, so for that case R2 rests on the changes to how words are split and collected.

Nothing is decided by a line's length: no line is cut, and none is refused or let through for being long. So R3 is met by each reading giving what it gives today, which the tests show by comparing the new splitter and the new search with `shlex` and the old search over lines that include open quotes, here-documents closed and not closed, and backticks. The existing tests in `tests/domain/test_shell.py`, `tests/domain/test_merge.py` and `tests/domain/test_guard.py` are not changed.

The changes have not been prototyped, so it is not yet shown that they reach the bound.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| No command the gate refuses today is let through. | R3 |

## Open questions from intent

### Q1: What does Claude Code do with a command when a hook runs out of time?
- answer: answered

From the code and Claude Code's documentation of hooks, read on 2026-12-26. A `PreToolUse` command hook that times out is cancelled, and by default the call goes on. A hook with `"onFailure": "block"` blocks the call instead. Every `PreToolUse` hook in `plugins/asdlc/hooks/hooks.json` sets it, with a timeout of 60 seconds, so a command the gate cannot judge in time is blocked and not run. `onFailure` needs Claude Code 2.1.295 or later. The documentation notes that timeouts work differently in Code Mode, which this spec does not cover. This was not tried in a live session.

So a slow line makes the session wait, and past 60 seconds loses the command; it does not get a command past the gate.

## Areas of concern

### C1: "About a second" is not a bound that can be checked
- owner: Bruk Habtu

The intent says the gate reads a line of this length "in about a second". R1 and R2 say under 2 seconds for each hook command, start included, on one machine. This is a looser reading than the words may mean. The proposal is to keep 2 seconds, because a `<<a` line of this length takes the guard 2.1 s today with most of it in ordinary per-character reading, and a tighter bound may need the readings rewritten.

### C2: Replacing the splitter can change what the gate reads
- owner: Bruk Habtu

The speed wanted and the constraint pull against each other here. A splitter that differs from `shlex` on some line could let through a command that is refused today, and comparing the two over chosen lines does not prove that no such line exists. The proposal is to accept that risk with a comparison over generated lines as well as written ones. The other choice is to leave `shlex` in place, in which case the backtick lines of R2 may stay over the bound.

### C3: Other shapes of long line were not timed
- owner: Bruk Habtu

R1 and R2 cover the shapes the intent names. Another shape may be slow for another reason, and this spec says nothing about it. By the answer to Q1, such a line is blocked if it passes 60 seconds.
