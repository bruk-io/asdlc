---
kind: spec
---
# Spec: A broken install lets a merge or push from a subfolder through

## Requirements

"A broken install" and "a repository that uses asdlc" are as in the spec of `broken-install-refuses-only-pushes`: `plugins/asdlc/scripts/run-gate` finds no `asdlc` to run, or the one it runs fails; and the repository holds a file under `intent/`, at its top folder, on its `main`. A call's folder is the `cwd` in the hook's input.

The requirements are about the two hooks that judge a merge or a push this way, `merge` and `guard`.

### R1: With a broken install, a Bash command that mentions a merge or a push is refused when the call's folder is below the top of a repository that uses asdlc

It mentions one as `broken-install-refuses-only-pushes.R2` says.

### R2: With a broken install, a call to a GitHub MCP tool that merges or turns on auto-merge is refused when the call's folder is below the top of a repository that uses asdlc

### R3: With a broken install, a merge or a push is not refused from any folder of a repository whose `main` holds nothing under `intent/` at its top

This includes a folder that holds an `intent/` of its own on `main`.

## Design

`run-gate` looks for `main` with `git -C <cwd> rev-parse`, which finds it from any folder, and then runs `git -C <cwd> ls-tree --name-only <ref> -- intent`. `ls-tree` reads that path from the folder it runs in and limits its listing to that folder, so from a subfolder it lists nothing and the script exits 0.

- `plugins/asdlc/scripts/run-gate`: that call takes `--full-tree`, which lists from the top of the repository wherever it runs (R1, R2). On `main` at 53e776f, with git 2.56.0, run from `plugins/`, the call without it printed nothing and the call with it printed `intent`. The script itself was not run from a subfolder while writing this.
- R3 then follows from the same call. Today a repository with no `intent/` at its top is refused from a folder that holds one, such as `sub/` with `sub/intent/`; after this it is not. The working merge hook already judges by the top of the repository (`_where` in `src/asdlc/cli.py`).
- What is matched as a merge or a push, the `write` hook and the script's header comment do not change. `README.md` needs no change.
- `tests/test_gate.py`: under `merge` and `guard`, a push and a merge command and an MCP merge tool call are refused from a subfolder of the `repository` fixture; a push from a folder holding its own `intent/`, in a repository with none at its top, is let through.

`old-install-judges-push` is planned and not built. Its design reads `intent/` on `main` as `run-gate` reads it today, also in each folder named by `git -C`. Whichever of the two is built later keeps the other's cases, and its read takes `--full-tree` too.

No requirement in force is ended.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A repository that does not use asdlc is not refused. | R3, for a push judged from a folder of that repository. Not met for a command run from a folder of an asdlc repository that changes to another repository before it pushes (C1). |
| A command that is neither a merge nor a push is let through, so a broken install can be repaired. | `broken-install-refuses-only-pushes.R1`, which this leaves in force. The design changes only what happens after a command is found to mention a merge or a push. |

## Open questions from intent

### Q1: Is the same true of a command that changes folder before it pushes?
- answer: answered

From the code: yes, in one direction. `run-gate` reads only the call's `cwd` and follows no `cd`, `pushd` or `git -C` in the command. So `cd <asdlc repository> && git push` from a folder of no asdlc repository is let through, and will be after this work. From a folder of an asdlc repository, subfolders included once this is built, such a command is refused wherever it changes to. This was read from the script and not tried. What to do about it is C1.

## Areas of concern

### C1: A push that changes folder is still judged by the folder it starts in
- owner: Bruk Habtu

The intent's outcome is that a merge or push in a repository that uses asdlc is refused from any folder of it. A push into such a repository by `cd` or `git -C` from outside it is let through with a broken install, and this spec does not change that. The other way round, a push from an asdlc repository into one that does not use asdlc is refused, against the first constraint; that happens today from the top folder, and after this from subfolders too.

Proposed: keep this work to the folder the call runs in, and take a change of folder as its own intent. Following one in a shell script, without asdlc, means reading the command line, which `guard-ignores-cd` does in Python. `old-install-judges-push` adds the `git -C` case for `git push` only, and leaves `cd` out (its C6). The other choice is to widen this spec, for example by also looking in each folder a command names.
