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

### R2: Without a grant, a merge or a push to `main` found with each open pair left out of the line is refused

A pair of backticks is open here when the shell runs it and the command it holds leaves a quote unclosed, once comments and the bodies of here-documents are left out. The line is read a second time with nothing such a pair holds left in the line around it. What the gate refuses today stays refused.

### R3: A line with no open pair, as R2 defines it, is judged as it is today

So a comment in backticks stays a comment. Each of these runs without a grant, with the `\n` in the last a line break:

- ``ls -l `# list first && gh pr merge 1 later` -a``
- ``ls `# afterwards; gh pr merge 1` ``
- ``ls `# run (gh pr merge 1) by hand` ``
- ``ls `# don't; gh pr merge 1` ``
- `` `#)gh pr merge 1` ``
- ``echo '`gh pr merge 1`' ``
- ``echo \`gh pr merge 1\` ``
- ``echo "`git branch --show-current`" ``
- ``ls # `gh pr merge 1` ``
- ``echo "$(echo '`gh pr merge 1`')" ``
- ``cat <<'EOF'\n`gh pr merge 1`\nEOF``

## Design

What was run on `main` at ec8469e, with `gh` replaced by a stand-in that records that it ran:

- The line of R1 is run by bash and not by zsh, and is not refused. The gate as it was before pull request 586 refused it. This is the intent's example: the backticks around it in the intent are part of the line.
- In that line the first pair holds one double quote. `_marked` puts it into the line it gives `_read`, where it is taken to open a quote that never closes, and the merge after it is not found.
- Reading the line with no backtick marked finds the merge, but also takes the comment in ``ls `# afterwards; gh pr merge 1` `` for commands, which neither shell runs. So that reading is not used.
- A trial of the reading below, with a simpler test for an open pair, refuses the line of R1 and none of the lines of R3.
- Of about 14 million random short lines that hold a backtick and a merge, about 500, repeats counted, were run by a shell and refused by the gate before pull request 586, and the trial does not refuse them. C3 gives two. The trial also refuses lines that neither shell runs: see C2.
- In lines built as a pair, a merge and a second pair, from 214 short fillings, the trial left unrefused no line that a shell ran and the gate before pull request 586 refused.
- The intent's forms that only zsh has were not reproduced. The intent does not give them.

The design adds a second reading, used only for a line with an open pair:

- `src/asdlc/domain/shell.py`: a new function says whether a command leaves a quote unclosed, following the shell's quoting as `_marked` does, with `$'...'` and the fresh quoting inside `$(...)`, and leaving out comments and here-document bodies. A second reading reads as `parts` does, except that `_marked` puts nothing of an open pair into the line. The command kept for the pair is read as before. `parts` itself does not change.
- `src/asdlc/domain/merge.py`: the acts of a line are those of `parts`. When that reading has none and the line has an open pair, they are those of the second reading. So a line refused today keeps its refusal and its reason.
- `src/asdlc/cli.py`: `_merge_hook` asks `_where` for the folders of both readings and passes both to the decision.
- `plugins/asdlc/scripts/run-gate` does not change.
- `tests/domain/test_shell.py` and `tests/domain/test_merge.py` cover R1 to R3, and which quotes count as unclosed.

`push_folders`, which the guard reads by, is not changed: the intent is about the merge gate.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Ordinary commands that run no merge are not refused. | R3. The only lines that can be newly refused leave a quote unclosed inside backticks, which this spec takes for a mistake and not an ordinary command. C2 puts that to the owner |

## Open questions from intent

### Q1: Is a line that has to be mangled on purpose one the gate is meant to stop?
- answer: carried

Not answered by the intent or the code. `src/asdlc/domain/merge.py` says the hooks stop accidents and are no sandbox, which does not say where a mangled line falls. Carried to C1.

## Areas of concern

### C1: The gate may not be meant to stop a line mangled on purpose
- owner: Bruk Habtu

This draft is written as if the answer is yes, since the second reading is small and reuses code that is there. It is a proposal and not a decision. If the answer is no, R1 and R2 fall away, and the intent's outcome is met by a spec that says why the gate does not refuse these lines, or the intent is closed.

### C2: Some lines that run no merge are newly refused
- owner: Bruk Habtu

A line with an open pair and a merge written outside the backticks can now be refused though neither shell runs it, such as ``=(gh pr merge 1`"`)``. Each leaves a quote unclosed inside backticks, so the spec does not count it as an ordinary command. `gate-reads-backtick-commands.R2` and `gate-reads-backtick-commands.R3`, which are in force, are about backticks adding a refusal. Here the merge refused is written outside them, and backticks in quotes, behind a backslash, in a comment or in a here-document body make no pair. So both are kept. The proposal is to accept these refusals.

### C3: Some lines the gate used to refuse are still not refused
- owner: Bruk Habtu

The second reading restores lines that an open pair hides, and not every line that pull request 586 let through. Both shells run the merge in ``$(gh pr merge 1)` # `\``, where a backslash ends the line. A trial also found ``` `# '`<<E\n# '$(gh pr merge 1) ```, with `\n` a line break, which both shells run. Neither has an open pair, and the trial refuses neither. The intent's forms that only zsh has are not given, so whether they are restored is not known.

Reading every such line with no backtick marked would refuse ordinary comments in backticks, against the intent's constraint, and was not shown to catch these. The proposal is to leave them: the two shown end in a stray backslash or open a here-document that is never closed, which an ordinary command does not.
