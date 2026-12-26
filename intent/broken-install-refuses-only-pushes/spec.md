---
kind: spec
---
# Spec: When asdlc is broken, run-gate refuses any command whose payload merely contains push or merge, such as in a path

## Requirements

"A broken install" is one where `plugins/asdlc/scripts/run-gate` finds no `asdlc` to run, or the one it runs fails. "A repository that uses asdlc" is one with a file under `intent/` on its `main`, as `run-gate` reads it today.

### R1: With a broken install, nothing in the hook's input outside the tool's name and the command causes a refusal

This covers `cwd`, `transcript_path` and a Bash call's `description`. A call whose command holds none of `merge`, `push` and `git/refs` is let through, whatever the rest holds, so the commands that repair an install can be run. A command that itself holds one of those words, in a path or otherwise, is refused as today (C1).

### R2: With a broken install, a Bash command that mentions a merge or a push is refused in a repository that uses asdlc

It mentions one when it holds `merge`, `push` or `git/refs`, in any letter case.

### R3: With a broken install, a call to a GitHub MCP tool that merges or turns on auto-merge is refused in a repository that uses asdlc

The tools are the ones the second `PreToolUse` matcher in `plugins/asdlc/hooks/hooks.json` names.

### R4: With a broken install, a call whose command cannot be read out of the hook's input is judged on the whole input

A Bash call of that kind is refused when its input holds `merge`, `push` or `git/refs`, in any letter case, in a repository that uses asdlc.

## Design

Today `run-gate` matches `*merge* | *push* | *git/refs*` against the whole of the hook's input. On `main` at 64be351, with no installed command, `ls` with a `transcript_path` under `/x/merge-notes/` was refused. The match is also case-sensitive, so a `gh api graphql` command naming only `enablePullRequestAutoMerge` was let through, against the intent's first constraint.

- `plugins/asdlc/scripts/run-gate`: when asdlc cannot answer, the script reads `tool_name` and, for `Bash`, `tool_input.command` out of the input, and matches only those, without regard to letter case (R1, R2). It reads them with POSIX tools, because a broken install may have no Python and `jq` is not something the plugin requires. The read takes a JSON string with its escapes, so a quote inside the command does not cut it short.
- A tool other than `Bash` reaches this script only through the MCP matcher, whose tool names all hold `merge` (R3).
- When either cannot be read, the whole input is matched, as today (R4).
- The check for `intent/` on `main`, which reads `cwd`, does not change. The script's header comment says what is now matched. `README.md` already says that a command that mentions a merge or a push is refused, and stays.
- `tests/test_gate.py`: `merge` and `push` in `cwd`, `transcript_path` and `description` refuse nothing; a merge and a push are still refused, with `enablePullRequestAutoMerge` among them; each form of MCP merge tool is refused; a command with an escaped quote before `push` is refused; an input with no readable command is judged whole.

The plan of `old-install-judges-push` changes the same script. Whichever is built second starts from the other's text.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| With a broken install, a merge or a push is still refused in a repository that uses asdlc, including a merge through a GitHub MCP tool. | R2, R3 and R4. Not met for a merge or a push that the command does not name (C2). |
| A broken install can still be repaired from the session. | R1: the hook's paths no longer refuse a repair command. A repair command that itself holds one of the words is refused (C1). |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: A command that only mentions a push or a merge cannot be told from one that does it
- owner: Bruk Habtu

The outcome says a command that is neither a merge nor a push is let through, whatever the paths in the hook's input contain. The first constraint says a merge or a push is still refused. A command is part of the hook's input, so `ls /x/merge-notes` is such a command with such a path. Without asdlc, only a shell script reading the text is left to judge it, and a path is not safe to skip: `gh api repos/<owner>/<repo>/pulls/5/merge` is a merge written as one. So both cannot hold in full. Under R1 and R2 the outcome is met for paths outside the command and not for paths inside it.

Proposed: accept that. The refusal then matches what `README.md` says. The other way is to refuse only a command that also has `git` or `gh` as a word, which lets `ls /x/merge-notes` through, still refuses `git -C /x/push-notes status`, and lets through a script such as `./push.sh` that is refused today.

### C2: A push that the command does not name is not refused
- owner: Bruk Habtu

A script, an alias or a recipe can merge or push under a name that holds none of the words. It is let through with a broken install today, and this work does not change that. `unaccepted-work-on-main.C1` raised the same limit for the hooks.

Proposed: accept it, and read the constraint as covering what the command names.
