---
kind: spec
---
# Spec: The merge gate does not read commands inside backticks

## Requirements

### R1: A command in backticks that the shell runs is judged as the same command written plainly

Without a grant, each of ``x=`gh pr merge 1` ``, ``echo "`git push origin main`" `` and `` `git push origin main` `` is refused. The same holds for any other command in such backticks that would be refused on its own, backticks nested with `\`` among them. A comment inside backticks ends at the closing one, so ``echo `date # now` `gh pr merge 1` `` is refused. The body of a here-document whose delimiter is neither quoted nor escaped is outside this requirement: the shell runs backticks there, and C1 covers them.

### R2: Backticks the shell does not run add no refusal

This covers backticks inside single quotes, behind a backslash, in a comment, and in the body of a here-document whose delimiter is quoted or escaped. It covers single quotes inside a `$(...)` that is itself in double quotes, as in ``echo "$(echo '`gh pr merge 1`')" ``, and inside a `$(...)` that is itself quoted or escaped away, as in ``echo '$(`gh pr merge 1`)' ``. A line that is refused today for another reason stays refused (C5).

### R3: A line is not refused for backticks that run nothing the gate refuses

``echo "`git branch --show-current`" `` and ``x=`gh pr view 1` `` run without a grant.

### R4: With a grant, the main agent can run a merge or a push to `main` that is in backticks

A subagent is still refused.

## Design

What the code does today, read on `main`: `parts` in `src/asdlc/domain/shell.py` reads a command inside `$(...)` through `_substituted`, and has no reading of backticks. `_commands` takes the quotes off each word, so by then ``echo '`x`' `` and ``echo "`x`" `` are the same. Backticks therefore have to be found in the line before it is split into words. `_as_read` has by then dropped comments and the body of a here-document whose delimiter is a plain or quoted name. It keeps the body after `<<\EOF` or `<<'END-1'`.

- `src/asdlc/domain/shell.py`: a new function reads the line as it was given, before `_as_read`, the way the shell quotes it: single quotes and a backslash hide a backtick, double quotes do not, and a `$(...)` that the shell runs starts its own quoting. It puts a marker before the opening backtick of each pair that the shell runs, and keeps the command inside that pair under that marker. It takes off the backslash before a backtick, a backslash or a `$` inside the pair, so that nested backticks are read (R1, R2).
- It marks no backtick in a comment or in the body of a here-document, whatever characters the delimiter holds (R2, C1).
- It takes out of the line a comment that starts inside a pair, up to the closing backtick and not past it. So `_as_read`, which drops a comment to the end of the line, keeps what follows the pair (R1).
- A backtick with no partner gives the rest of the line. A shell refuses such a line.
- `parts` marks the line once, then reads it as it does today. Where a word holds a marker, it reads the command kept under it the way it reads a `$(...)`: in the folder the line has reached, with a `cd` inside ending there. That command is a line of its own, so it is marked in turn (R1).
- Reading the inside of a `$(...)` marks nothing: a backtick in a `$(...)` that the shell runs already has its marker, and one in a `$(...)` that was in single quotes or escaped has none (R1, R2). Each marked command is read once.
- `_commands` leaves out the file a redirection names. It keeps a marker from such a word, since the shell runs backticks there (R1).
- A marker is taken off a word before the word is judged, so the words of the line around the backticks stay as they are (R3).
- `src/asdlc/domain/merge.py` does not change. `acts` and `refusal` judge the added commands like any other (R1, R3, R4).
- `tests/domain/test_shell.py` covers what is and is not read, and `tests/domain/test_merge.py` covers the commands of R1 and the lines of R2 and R3.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Backticks the shell does not run, such as those inside single quotes, do not get a command refused. | R2. A line refused today for another reason stays refused (C5) |
| A command that merges nothing, moves no `main` and records no grant is not refused. | R3 for what backticks add. With a failed install it is not met, today or after this work (C3) |
| With a grant, the session's main agent can still merge and push to `main`. | R4 |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: Backticks in the body of an unquoted here-document are still not judged
- owner: Bruk Habtu

The shell runs backticks in the body of a here-document whose delimiter is not quoted or escaped. `parts` drops such a body when the delimiter is a name, so a merge written there gets past the gate, as one in `$(...)` does. None of the intent's three commands has this form, and R1 leaves it out.

**Decided 2026-12-25 by an agent in the owner's place:** leave it out, for an intent of its own that takes both kinds of substitution.

Reason: the intent's three commands do not have this form, and the body is missed for `$(...)` today too.

Not taken: widening R1 to here-document bodies.

### C2: A push whose branch comes from backticks can still move `main`
- owner: Bruk Habtu

With `main` checked out, `$(git branch --show-current)` as a refspec is taken for `main`, because `_names_main` in `merge.py` looks for a `$`. ``git push origin `git branch --show-current` `` is not refused, since no word of it names `main`; this was run on `main` at 64be351. This spec reads the command inside the backticks and leaves the words around it alone.

**Decided 2026-12-25 by an agent in the owner's place:** leave it out, for an intent of its own.

Reason: it is about the words around the backticks, which are judged today as this spec leaves them.

Not taken: refusing here every push whose branch comes from backticks.

### C3: A failed install refuses commands that merge and push nothing
- owner: Bruk Habtu

`plugins/asdlc/scripts/run-gate` refuses, in a repository that uses asdlc, any command whose payload holds `merge`, `push` or `git/refs` when the hook cannot run. That conflicts with the second constraint as written, and `unaccepted-work-on-main.R10` asks that a command be refused when the hook fails. This work adds no such refusal.

**Decided 2026-12-25 by an agent in the owner's place:** leave it to `broken-install-refuses-only-pushes`.

Reason: this work adds no refusal, and that intent is about this script.

Not taken: changing `run-gate` here.

### C4: Other work reads the same function
- owner: Bruk Habtu

The accepted spec of `push-behind-shell-syntax-seen` says `parts` reads for the merge gate as it does today, gives the guard a reading that finds commands as `parts` does, and lists backticks as not judged. Its plan is open in pull request 270. Built after this, its reading may judge a push in backticks too, which its requirements do not forbid. The intents `gate-ignores-quoted-substitution` and `gate-reads-past-command-prefixes` also concern what `parts` reads.

**Decided 2026-12-25 by an agent in the owner's place:** this work changes only what the merge gate reads, and whichever is built second takes in the other's reading.

Reason: the guard judging a push in backticks refuses nothing its requirements allow by name.

Not taken: making this work wait for that one.

### C5: Some here-document bodies are read as commands
- owner: Bruk Habtu

`_as_read` keeps the body of a here-document whose delimiter is escaped, or holds more than a name, such as `<<\EOF` or `<<'END-1'`, and `parts` splits it into commands. So ``cat <<\EOF\n`true && gh pr merge 1`\nEOF``, with each `\n` a line break, is refused today, though the shell runs nothing in that body. This work adds no refusal there and takes none away.

**Decided 2026-12-25 by an agent in the owner's place:** leave it as it is, for an intent of its own.

Reason: this work adds no refusal there and takes none away.

Not taken: changing how those bodies are read as part of this work.
