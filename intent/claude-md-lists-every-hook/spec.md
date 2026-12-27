---
kind: spec
---
# Spec: CLAUDE.md says hooks.json registers three hooks and leaves out the merge gate

## Requirements

### R1: `CLAUDE.md` names every command that `plugins/asdlc/hooks/hooks.json` registers as a hook, and says when each runs

The commands, as the file has them today:

- `scripts/install`, when a session starts, resumes or forks
- `scripts/install restore`, after `/clear`
- `asdlc hook run revoke`, when a session resumes and when it ends
- `asdlc hook run merge`, through `scripts/run-gate`, before Bash and before the MCP tools that merge a pull request or turn on auto-merge
- `asdlc hook run guard`, through `scripts/run-gate`, before Claude runs `git push` or `git -C <folder> push`
- `asdlc hook run lint`, after Claude edits or writes a file
- `asdlc hook run grant`, when a person runs `/asdlc:allow-merge`

When the file registers other hooks at the time this is built, `CLAUDE.md` agrees with the file as it is then.

### R2: `CLAUDE.md` says that `hooks.json` also registers the hooks module `register.tsx`, which is behind `/asdlc`

### R3: `CLAUDE.md` says nothing about `hooks.json` that the file does not bear out

This covers a count of the hooks. "Registers three hooks" is gone.

## Design

The one file that changes is `CLAUDE.md`. In its Layout section, the sentence in the `plugins/asdlc/` entry that starts "`hooks/hooks.json` registers three hooks" is rewritten to name what the file registers, with no count, so that there is no number to fall out of date.

The hooks module is in the requirements because `hooks.json` registers it, under `modules`, though the intent's problem does not mention it. `plugins/asdlc/hooks/register.tsx` adds the `/asdlc` command and its progress pane.

The specs for `push-behind-shell-syntax-seen` and `merged-changes-reach-installs` plan changes to what `hooks.json` registers. The sentence is written from the file as it is when this is built, which is why R1 ends as it does.

No test is added. The requirements are checked by reading the sentence against `plugins/asdlc/hooks/hooks.json` in the pull request that builds them. A test that holds `CLAUDE.md` to the file is more than the intent asks.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The hooks behave as they do now. | The design changes `CLAUDE.md` alone. `hooks.json`, the scripts, the module and the package are not touched. |

## Open questions from intent

## Areas of concern
