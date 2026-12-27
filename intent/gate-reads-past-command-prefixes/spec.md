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
- `env` with `-C`, written alone, joined to its folder or among other short options, or with `--chdir` or `--chdir=<folder>`, is left as it is read today, so nothing after it is judged (C2).
- `command` with `v` or `V` among its options is left as it is read today, so nothing after it is judged (R3).

`acts`, the refusal and `plugins/asdlc/hooks/hooks.json` do not change: the merge gate already starts for every Bash command. `programs`, in the same file as `parts`, shares nothing with this reading and does not change. Accepted specs also have the guard read through `parts`, so this change reaches the guard once they are built (C1).

`tests/domain/test_merge.py` covers the commands of R1 to R3, and `tests/domain/test_shell.py` what `parts` gives for each prefix. `tests/domain/test_merge.py` also checks that, with `main` checked out in the line's folder, nothing is found in `env -C <folder> git push`, `env -C<folder> git push`, `env --chdir <folder> git push` or `env --chdir=<folder> git push` (C2).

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

Three accepted specs have the guard read a line through `parts`, so what this work adds to `parts` reaches the guard too:

- `push-behind-shell-syntax-seen` has the guard find the commands of every line as `parts` does. Its C5 says that `time -p git push` and `env -i git push` are not judged, and neither would then hold: both would be judged.
- `guard-ignores-cd`, in its spec and plan, reads a line with `cd`, `pushd`, `popd` or `git -C` through `parts`, so a push behind one of these prefixes on such a line is judged.
- `commit-and-push-judged` uses `parts` to find a commit before a push, so a commit or a push behind one of these prefixes is seen there, and `git commit -m x && time -p git push` is refused.

No requirement of the three is contradicted as far as was read.

**Decided 2026-12-25 by an agent in the owner's place:** accept it, and keep one reading for the guard and the gate. `time -p git push` and `env -i git push` are then judged by the guard too.

Reason: judging them is what the guard is for, and no requirement of the three specs is contradicted as far as was read.

Not taken: giving the merge gate a reading of its own, so that the guard goes on missing these pushes.

### C2: A folder given to `env` with `-C` is not followed
- owner: Bruk Habtu

`env -C <folder> git push` is not refused today, because `-C` is taken for the program, and the same holds for `-C<folder>` and `--chdir`. Dropping the option with its folder and not following it would judge the push against the wrong checkout, which could refuse a command that moves no `main`.

**Decided 2026-12-25 by an agent in the owner's place:** leave `env -C` and `--chdir` unread, as today.

Reason: following the folder wrongly could refuse a command that moves no `main`, and the seven commands do not need it.

Not taken: judging what follows against the line's own folder, or following the folder in this work.

### C3: Other ways of writing these prefixes are still not read
- owner: Bruk Habtu

`env -S`, a path to `time` with `-o` or `-f`, and programs such as `stdbuf` or `ionice` are outside the intent's seven commands. So are `bash -c`, an alias and a script, which the README already states, and backticks, which have the intent `gate-reads-backtick-commands`.

**Decided 2026-12-25 by an agent in the owner's place:** leave them.

Reason: they are outside the intent's seven commands.

Not taken: widening the work to other prefixes.
