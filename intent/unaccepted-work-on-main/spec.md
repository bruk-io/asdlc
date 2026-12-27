---
kind: spec
---
# Spec: Nothing reaches main unless a person accepted it

## Requirements

### R1: Without a grant, an agent's command that merges a pull request is refused

`gh pr merge`, a `gh api` call to a merge route, and a GitHub MCP tool that merges, alone or as part of a longer command line.

### R2: Without a grant, an agent's `git push` that would move `main` is refused

Whether `main` is named in the push, or is where the current branch would be pushed, or is taken by `--all` or `--mirror`.

### R3: A person grants by typing `/asdlc:allow-merge` in the session

### R4: Nothing but a person typing the command records a grant

The model cannot run the command, and a prompt that only mentions it grants nothing.

### R5: With a grant, the session's main agent can merge and can push to `main`

### R6: A grant covers no subagent

### R7: A grant covers no other session

### R8: A grant ends when its session ends

### R9: A refusal says why and tells the agent to ask the person

### R10: When the hook that judges a merge or a push fails, the command is refused

### R11: When the install failed, a push in a repository that uses asdlc is refused

### R12: In a repository with no `intent/` on its `main`, nothing is refused

### R13: The install runs when a session starts, resumes or forks, and not after `/clear` or compaction

### R14: `asdlc` is still on the session's `PATH` after `/clear` and after compaction

## Design

A grant is a file named for the session, under the plugin's data folder. A hook writes it, a hook reads it, and a hook removes it.

- `plugins/asdlc/skills/allow-merge/SKILL.md` (new): the command, with `disable-model-invocation: true`. Its body only says that a grant was recorded.
- `plugins/asdlc/hooks/hooks.json`:
  - A `UserPromptExpansion` hook matched on the command writes the grant (R3, R4). `UserPromptSubmit` is not used: it also fires for scheduled runs, background agents' reports and other sessions' messages, and its input does not say which.
  - A `PreToolUse` hook on `Bash` and on the GitHub MCP merge tools, with `"onFailure": "block"`, judges merges and pushes to `main` (R1, R2, R5, R10). It reads the whole command itself and does not rely on an `if` filter, which the documentation calls best-effort.
  - A call that carries `agent_id` comes from a subagent and is judged as having no grant (R6).
  - A `SessionEnd` hook removes the grant (R8).
  - `SessionStart` gets the matcher `startup|resume|fork` (R13).
  - The guard hook gets `"onFailure": "block"`, and exits 2 when the command is missing and the repository uses asdlc (R11).
- `src/asdlc/domain/merge.py` (new): decides from a command's words, the current branch and whether there is a grant. `src/asdlc/domain/shell.py` already splits a command line into its parts and finds `git push`; it gains the other cases.
- `src/asdlc/io/hook.py` gains the session id, the agent id and the command name. `src/asdlc/io/grants.py` (new) writes, reads and removes a grant.
- `src/asdlc/presentation/hook.py` words the refusal (R9). `src/asdlc/cli.py` gains the hooks `grant`, `revoke` and `merge` under `hook run`.
- `README.md` describes the command.

A minimum Claude Code version of 2.1.295 comes with `onFailure`.

## How each constraint in the intent is met

The intent states no constraint.

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: How does the requester give the instruction, so that it can be told apart from an agent saying it was given?
- answer: answered

From the requester: they type it in the session. The design makes that a user-only command (R3, R4). What can still get round it is C1.

### Q2: How long does an instruction last, and what does it cover: one pull request, one piece of work, or a whole session?
- answer: answered

From the requester: until the session ends, for every pull request that session handles.

### Q3: What must not break?
- answer: carried

Not answered. Carried to C2.

### Q4: How will the requester judge that it worked?
- answer: carried

Not answered. Carried to C3.

### Q5: Is requiring a pull request on `main` part of this work, or a setting the requester makes by hand?
- answer: carried

Not answered. Carried to C4.

## Areas of concern

### C1: An agent with a shell can get round the hooks
- owner: Bruk Habtu

The outcomes say an agent without the instruction cannot merge or push to `main`. A hook judges the command it is shown. A script, an alias, a direct API call, or writing the grant file by hand is not stopped. So those outcomes are not met against an agent that sets out to get round them. Proposed: accept this, and describe the hooks as stopping accidents.

It is also not tested whether a scheduled task that an agent creates, with the command as its prompt, counts as typed. The first step of building this has to try it. If it does, R4 is not met by this design.

### C2: What must not break is not known
- owner: Bruk Habtu

The plugin is installed for every repository, so without a limit these hooks would block merges everywhere. Proposed: R12, which limits them to repositories with `intent/` on `main`.

### C3: How success is judged is not known
- owner: Bruk Habtu

Proposed: in a session with no grant, `gh pr merge` on a real pull request is refused; after the command is typed, the same merge works.

### C4: The hooks do not protect `main` from anything outside Claude Code
- owner: Bruk Habtu

`main` does not require a pull request. Proposed: the requester turns that on by hand, and it is not part of this work.

### C5: The skills and accepted requirements say they never merge
- owner: Bruk Habtu

`capture-intent.R8`, `generate-spec.R13`, `generate-plan.R12`, `generate-tasks.R24` and `building-a-task.R31` each say a skill or the builder never merges. A grant lets the session merge, and that session may have run the skill. Proposed: keep them. A skill never merges of its own accord, and the merge is the person's instruction.

### C6: A user-only command cannot have the eval cases a skill must have
- owner: Bruk Habtu

`capture-intent.R14` makes `just check` fail when a skill has no case where it must act and one where it must stay out. A command the model cannot load has no acting case. Proposed: the check passes over a skill with `disable-model-invocation: true`, and the hooks are tested in the test suite instead. That changes a check, so it is the owner's call.

### C7: Three facts about Claude Code are undocumented
- owner: Bruk Habtu

Whether the main agent's calls carry no `agent_id`, whether hooks fire inside Workflow agents, and whether `asdlc` stays on `PATH` after `/clear` without a reinstall. R6, R1 and R14 rest on them. Proposed: the plan's first step tries all three.
