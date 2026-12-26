---
kind: spec
---
# Spec: The merge gate misses a push or merge behind a prefix with an option, a path to env, nice or elif

## Requirements

### R1: Without a grant, each of the intent's seven commands is refused

`env -u GH_TOKEN git push origin main`, `command -p git push origin main`, `time -p git push origin main`, `/usr/bin/env git push origin main`, `/usr/bin/env gh pr merge 1`, `nice git push origin main` and `if false; then :; elif git push origin main; then :; fi`.

### R2: Without a grant, `gh pr merge 1` is refused behind each of those prefixes

`env -u GH_TOKEN`, `command -p`, `time -p`, `/usr/bin/env`, `nice` and `elif`.

### R3: A command that only looks a program up, or unsets a name, is not refused

`command -v git push origin main` and `command -V gh pr merge 1` run neither program. `env -u git push origin main` unsets `git` and runs `push`.

## Design

What the code does today, read on `main`: `acts` in `src/asdlc/domain/merge.py` judges the commands that `parts` in `src/asdlc/domain/shell.py` gives, and takes the first word of each for its program. `_unwrapped`, in the same file, drops `env`, `command` and `time` but not their options, so `-u` or `-p` is taken for the program. It matches `env` by the whole word, so `/usr/bin/env` is not dropped. It knows neither `nice` nor `elif`.

All of the change is in `src/asdlc/domain/shell.py`, in what `_unwrapped` drops:

- `elif` joins the words that come before a command (R1, R2).
- `env`, `command`, `time` and `nice` are read as the other wrappers are: their options are dropped with them. `-u` and `--unset` of `env`, and `-n` and `--adjustment` of `nice`, take the word after them (R1, R2, R3).
- `env` and `nice` are known by the last part of a path, as `acts` already knows `git` and `gh` (R1, R2).
- `command` with `v` or `V` among its options is left as it is read today, so nothing after it is judged (R3).

`acts`, the refusal and `plugins/asdlc/hooks/hooks.json` do not change: the merge gate already starts for every Bash command. `programs`, in the same file as `parts`, shares nothing with this reading and does not change.

`tests/domain/test_merge.py` covers the commands of R1 to R3, and `tests/domain/test_shell.py` what `parts` gives for each prefix.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A command that merges nothing, moves no `main` and records no grant is not refused. | R3 and the design, which changes only which word is taken for the program |
| With a grant, the session's main agent can still merge and push to `main`. | `unaccepted-work-on-main.R5`, which stays in force: `refusal` in `src/asdlc/domain/merge.py` does not change |

## Open questions from intent

### Q1: How does this fit with `push-behind-shell-syntax-seen`, since both concern a command that sits behind a prefix?
- answer: answered

From the code and that intent's spec. That work is about the guard, which today reads a push with `push_folder`. Its design has the guard find commands as `parts` does, and keeps `parts` answering as before for the merge gate. This work changes what `parts` answers, for the merge gate's sake. Neither needs the other to be built first. What the two then share is in C1.

## Areas of concern

### C1: The guard would read these prefixes too
- owner: Bruk Habtu

Once the guard finds commands as `parts` does, it also judges a push behind the prefixes this work adds. `push-behind-shell-syntax-seen` says in its C5 that `time -p git push` is not judged, which would then no longer hold. No requirement of that spec is contradicted as far as was read: a plain push is judged as before. Proposed: accept this, and keep one reading for the guard and the gate.

### C2: A folder given to `env` with `-C` is not followed
- owner: Bruk Habtu

`env -C <folder> git push` is not refused today, because `-C` is taken for the program. Dropping `-C` with its value and not following it would judge the push against the wrong checkout, which could refuse a command that moves no `main`. Proposed: leave it unread, as today, and capture it as an intent of its own if it matters.

### C3: Other ways of writing these prefixes are still not read
- owner: Bruk Habtu

`env -S`, a path to `time` with `-o` or `-f`, and programs such as `stdbuf` or `ionice` are outside the intent's seven commands. So are `bash -c`, an alias and a script, which the README already states, and backticks, which have the intent `gate-reads-backtick-commands`. Proposed: leave them.
