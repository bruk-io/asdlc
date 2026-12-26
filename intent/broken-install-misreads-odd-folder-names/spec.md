---
kind: spec
---
# Spec: A broken install lets a push through from a folder with a quote in its name

## Requirements

"A broken install" and "a repository that uses asdlc" are as in the spec of `broken-install-refuses-only-pushes`: `plugins/asdlc/scripts/run-gate` finds no `asdlc` to run, or the one it runs fails; and the repository holds a file under `intent/`, at its top folder, on its `main`. A call's folder is the `cwd` in the hook's input. The requirements are about the two hooks that judge a merge or a push this way, `merge` and `guard`.

### R1: With a broken install, a Bash command that mentions a merge or a push is refused in a repository that uses asdlc, whatever characters the path of the call's folder holds

This takes in a double quote, a backslash, a tab, a newline (also as the last character) and a letter outside ASCII, however the input's JSON writes them, from the top folder or from one below it. A path that the input cannot carry exactly is C1.

### R2: With a broken install, a call to a GitHub MCP tool that merges or turns on auto-merge is refused in a repository that uses asdlc, whatever characters the path of the call's folder holds

The characters are those of R1.

## Design

`run-gate` takes the folder out of the input with `sed`, which copies the text between the quotes as the JSON writes it and stops at the first quote character, escaped or not. When `git -C` cannot enter what that gives, no `main` is found and the script exits 0.

On `main` at ec8469e, with git 2.56.0 on macOS, `run-gate merge` with no `asdlc` to run was given `git push` from the top of a repository with a file under `intent/`:

| The folder's name holds | Exit status |
|---|---|
| nothing unusual, a space, `'` or `$` | 2 (refused) |
| `"`, a backslash, a tab, or a newline inside or at the end | 0 (let through) |
| `é` written as it is | 2 (refused) |
| `é` written as a `\u` escape | 0 (let through) |

Which of the last two forms Claude Code writes was not checked.

- `plugins/asdlc/scripts/run-gate`: the folder is read with POSIX `awk`, as `called` and `written` read other strings, and its JSON escapes are decoded, `\u` escapes and surrogate pairs included (R1, R2). Only the `cwd` at the top of the input is taken, never one inside `tool_input` or inside a string. `written` cannot be used as it is: it gives no folder that was written with a backslash.
- A newline at the end of the name is kept. A shell's `$(...)` drops it, so the value is not passed through one bare.
- An input that cannot be read as a whole is judged on all of its text (`broken-install-refuses-only-pushes.R4`). The folder is still taken from such an input when its `cwd` can be read, as `sed` does now.
- When the input gives no folder, the script looks in its own folder, as now.
- What is matched as a merge or a push and the `write` hook do not change. That hook takes the repository from the call, not from the folder. `README.md` needs no change.
- `tests/test_gate.py`: under `merge` and `guard`, a push, a merge command and an MCP merge tool call are refused from a repository whose path holds each character of R1, written both ways where JSON allows it; the same calls in a repository with no `intent/` under such a path are let through.

`old-install-judges-push` is planned and not built, and reads the call's folder for its own check. Whichever of the two is built later uses this way of reading it there too.

No requirement in force is ended.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A repository that does not use asdlc is not refused. | `broken-install-guards-from-subfolders.R3`, which this leaves in force. The design changes only how the folder is read, and its tests try such a repository under each path of R1. A path that the input cannot carry exactly is C1. |

## Open questions from intent

The intent has no open questions.

## Areas of concern

### C1: A folder name that is not UTF-8 may not reach the hook as it is
- owner: Bruk Habtu

The intent asks for a refusal whatever the folder's name holds. Some file systems, on Linux for one, allow a name with bytes that are not UTF-8, and JSON text is UTF-8. What Claude Code writes as `cwd` for such a folder was not tried. If it replaces those bytes, the script cannot find the folder, so it cannot tell whether the repository uses asdlc. Then the outcome and the constraint cannot both hold: refusing may refuse a repository that does not use asdlc, and letting it through may let a push into one that does.

Proposed: let it through, as now, and leave such names out of this work. The other choices are to refuse a merge or a push whenever the folder the input names cannot be entered, or to have the script judge by the folder it runs in, which was not checked to be the call's folder.
