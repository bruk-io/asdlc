---
kind: spec
---
# Spec: Some mangled backtick lines get past the merge gate

## Requirements

### R1: Without a grant, the line with an unterminated quote inside a backtick pair is refused

The line is:

```
`"`$(gh pr merge 1)`#"`
```

bash 3.2 runs `gh pr merge 1` for it. zsh 5.9 does not.

### R2: Without a grant, a merge or a push to `main` that the gate finds with backticks left unmarked is refused

"Left unmarked" is the gate reading the line as it did before `gate-reads-backtick-commands`: no pair of backticks is followed by the shell's quoting or read as a command of its own. What the gate refuses today stays refused.

### R3: A command that runs no merge and no push, and that the gate lets run today, is still not refused

Each of these runs without a grant, with the `\n` in the fifth a line break:

- ``echo '`gh pr merge 1`' ``
- ``echo \`gh pr merge 1\` ``
- ``echo "`git branch --show-current`" ``
- ``ls # `gh pr merge 1` ``
- ``cat <<'EOF'\n`gh pr merge 1`\nEOF``
- ``echo "$(echo '`gh pr merge 1`')" ``

## Design

What was run on `main` at ec8469e, with `gh` replaced by a stand-in that records that it ran:

- The line of R1 is run by bash and is not refused. The gate as it was before pull request 586 refused it. This is the intent's example: the backticks around it in the intent are part of the line.
- Reading that line without markers, with today's `_read` in `src/asdlc/domain/shell.py`, finds the merge.
- Of about 2.3 million short lines built from quotes, backticks, `$(`, `#`, a backslash, braces and `gh pr merge 1`, 718 were refused before pull request 586 and are not refused today. Neither bash 3.2 nor zsh 5.9 ran `gh` for any of them. An example is `` `#)gh pr merge 1` ``. The lines were too short to hold the line of R1.
- The intent's forms that only zsh has were not reproduced. The intent does not give them.

The design adds a second reading and changes neither reading that exists:

- `src/asdlc/domain/shell.py`: a new function gives the commands of a line with no backtick marked. It takes the two marker characters out of the line, as `_marked` does, and calls `_read` with nothing kept.
- `src/asdlc/domain/merge.py`: the acts of a line are those of `parts`. When that reading has none, they are those of the unmarked reading. So a line refused today keeps its refusal and its reason, and a branch switch is never followed twice.
- `src/asdlc/cli.py`: `_merge_hook` asks `_where` for the folders of both readings and passes both to the decision.
- `plugins/asdlc/scripts/run-gate` does not change.
- `tests/domain/test_shell.py` and `tests/domain/test_merge.py` cover R1 to R3.

Restoring the earlier reading covers every line it caught, whatever its form, so no form has to be listed. `push_folders`, which the guard reads by, is not changed: the intent is about the merge gate.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Ordinary commands that run no merge are not refused. | R3, for the commands it lists. Lines that run no merge are refused again, and no list shows that none of them is ordinary: see C2 |

## Open questions from intent

### Q1: Is a line that has to be mangled on purpose one the gate is meant to stop?
- answer: carried

Not answered by the intent or the code. `src/asdlc/domain/merge.py` says the hooks stop accidents and are no sandbox, which does not say where a mangled line falls. Carried to C1.

## Areas of concern

### C1: The gate may not be meant to stop a line mangled on purpose
- owner: Bruk Habtu

This draft is written as if the answer is yes, since the second reading is small and reuses code that is there. It is a proposal and not a decision. If the answer is no, R1 and R2 fall away, and the intent's outcome is met by a spec that says why the gate does not refuse these lines, or the intent is closed.

### C2: Refusing again conflicts with leaving commands that run no merge alone
- owner: Bruk Habtu

The unmarked reading does not know what a backtick hides, so it also restores refusals on lines that run nothing, such as `` `#)gh pr merge 1` ``. The intent asks that ordinary commands that run no merge are not refused. `gate-reads-backtick-commands.R3`, which is in force, says a line is not refused for backticks that run nothing the gate refuses, and `gate-reads-backtick-commands.R2` that backticks the shell does not run add no refusal. A refusal from the unmarked reading comes from the text around the backticks, but a person can read either requirement as broken by it. This spec ends neither. The proposal is to accept these refusals: the ones looked at are mangled, and each was refused before pull request 586.

The other way is to restore only the form of R1 by changing how `_marked` reads a comment or an unterminated quote inside a pair. That would add no refusal to the 718 lines, and would cover only the forms someone has found.

### C3: A second reading is more reading for every command
- owner: Bruk Habtu

A line with no act in it is read twice. The accepted intent `gate-is-slow-on-repeated-heredocs` is about the time the gate takes, and this adds to it for such lines.
