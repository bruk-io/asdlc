---
kind: spec
---
# Spec: Build several tasks at once

## Requirements

A **builder** is Claude building a task with the `building-a-task` skill loaded. A **worker** is a builder that is a subagent of the person's session, started for one task.

### R1: The plugin has a worker agent whose brief is one task's id, and it builds that task

The brief holds the id, and `--resume` when the person asked for a started task to be picked up. The session puts no other text from the conversation in it.

### R2: Each worker runs in a worktree of its own, which Claude Code makes

`asdlc` makes no worktree and gains no command. When git does not ignore `.claude/worktrees/`, the session starts no worker and says what to add to `.gitignore`. Written to what C5 proposes for Q10.

### R3: A worker has the `building-a-task` skill loaded from its start

### R4: Asked for two or three tasks by id, the session starts one worker for each, all at once, and builds none itself

Asked for more than three, it starts none and says that three is the limit. Written to what C5 proposes for Q2: merging this spec accepts the number.

### R5: When one task is refused or ends as a draft, each of the other tasks asked for is still started and reaches its own result

### R6: The session's answer has a line for each task asked for

Each line gives the pull request's link and `ready`, `draft` or `plan`, or why nothing was built, including a worker that ended without a result. When a task's branch is left checked out in a worktree, the line gives the folder if the worker or `asdlc` reported it. The answer says that worktrees stay under `.claude/worktrees/` and how to remove one.

### R7: A worker runs `asdlc task stop` for failing checks at most three times, has at most 80 turns, and leaves its pull request a draft

The third run is with `--message`. Both numbers are what C7 proposes, and merging this spec accepts them. A check that fails for something outside its change, such as a port or a database another run holds, is reported with `--message` and no code is changed for it.

### R8: A builder works in the checkout it was started in, changes files only there, and gives `asdlc` no `--root`

- replaces: building-a-task.R24

### R9: A builder ends its work on a task with `asdlc task stop` and does not push the branch itself; a worker then lets go of the branch

- replaces: building-a-task.R30

When nothing is uncommitted, the worker's last act is `git switch --detach` in its own checkout. The branch and its commits stay. Otherwise it leaves the checkout as it is and reports its folder. A builder in the person's session stays on the task's branch, as today.

### R10: The README says how to find and pick up tasks after a run that was closed or interrupted, without the session

`asdlc task list` gives each task's state and pull request, `git worktree list` the folders, `git worktree remove` (after `git worktree unlock` when locked) frees a branch, and `asdlc task start --resume` picks the task up.

### R11: One eval case asks for two ready tasks and requires a worker and a pull request for each, and one where no worker may be started requires that none is

### R12: `asdlc task start` and `task stop` do not fail because another worktree of the clone is fetching

When `main` has moved, fetches run at once in one clone can each try to update `origin/main`, and one that loses exits with `cannot lock ref`. A fetch that still fails when tried again is a failed fetch, and `building-a-task.R10` holds for it, its 20 seconds included.

## Design

This rests on two things the intent states as decided: a skill now and a thin worker agent with this work, and no worktree made by asdlc. Everything said here about how Claude Code treats subagents and worktrees comes from its documentation, read on 2026-12-24, and none of it has been tried. Choices marked "proposed" are open, and each is named under Areas of concern. The fetch failure behind R12 was reproduced with `io.git.fetch`: three worktrees of one clone, `main` moved before each of 20 rounds, and 40 of 60 fetches failed.

- **The agent**, `plugins/asdlc/agents/task-builder.md` (new): `name`, `description` (for one of several tasks, so a single task is not handed to it), `skills` naming `building-a-task`, `isolation: worktree`, `disallowedTools: Agent`, and `maxTurns: 80` (R7), twice the `max_turns` of the one-task case. Claude Code ignores `hooks`, `mcpServers` and `permissionMode` on a plugin's agent.
- **The agent's body** holds what only a worker does: build the one task in the brief; the worktree is a fresh checkout, so set it up as the repository's instructions say; give `asdlc task stop` the longest timeout the Bash tool allows; R7's three runs of `task stop`; R9's detach; end the answer with the folder when the branch is still held.
- **The skill**, `plugins/asdlc/skills/building-a-task/SKILL.md`, gains a short part before step 1 for two or more tasks (R2, R4, R6). It has each worker's Agent call pass `isolation: "worktree"` and give no `name`. By Claude Code's documentation, in an interactive session with agent teams enabled, a subagent spawned with a `name`, and no `isolation` on the call, launches as a teammate: the `isolation` in the agent's frontmatter does not prevent it, so the worker would run in the person's checkout, and a teammate does not get the definition's `skills` (R3). "Work in the checkout the session is in" becomes the checkout the builder was started in, and the `description` covers several tasks. It keeps "Run no `git worktree` command". The worker preloads the same file, so the new part has to read correctly to a builder given one id. `building-a-task.R21` stays true: the skill still loads inline in the session asked. `building-a-task.R22` holds as titled; its detail says a worktree is Claude Code's to make "when the person asks for one", and this design takes asking for several tasks as enough (C5).
- **One task** is built in the person's session, as today (proposed). **The person names the tasks** (proposed): with none named, `building-a-task.R23` holds and none is started. **The limit** is three (R4).
- **The claim.** Nothing new: `task start` pushes the branch, so one task cannot be claimed twice.
- **The code** (R12). `fetch` in `src/asdlc/io/git.py` tries again when git exits non-zero, three tries in all, which share the one time limit; a fetch that reaches the limit is not tried again. With three tries the reproduction above had no failure in 60. `tests/io/test_git.py` gains two tests on a real clone whose `main` has moved, with a `reference-transaction` hook that refuses the update: refusing once, `fetch` returns true; refusing every time, it returns false. Nothing else in `src/asdlc` changes.
- **A branch the session holds.** A task built singly leaves the person's checkout on its branch. A worker asked to resume it is refused, and the reason names that folder. The line repeats it; the session does not move the person's checkout. The person switches away, or asks for that task alone.
- **Merging.** A grant covers no subagent (`unaccepted-work-on-main.R6`).
- **Eval.** `plugins/asdlc/evals/build-two-ready-tasks/case.yaml` (new), with its `scaffold.sh` (new) and `Agent` in its `allowed_tools`, so `just eval` does not change. The case where no worker may be started is `plugins/asdlc/evals/build-a-ready-task/case.yaml`, which gains a grader (proposed, as it rests on one task staying in the session).
- **README and `CLAUDE.md`.** `README.md` gains R10 and `.worktreeinclude`, and loses "Building more than one task at once" under what is not built. `CLAUDE.md` says the plugin has an agent.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| asdlc makes no worktree (decided by the requester on 2026-11-19). | R2 |
| "A skill now and an agent later" (chosen by the requester, building-a-task spec Q4): "A thin worker agent that preloads the skill, and gives each task a fresh context, comes with the later work on starting several tasks at once." | R1, R3 |
| Building one task, as it works today, does not break. | R8, R9, and the other `building-a-task` requirements stay in force |
| `asdlc task start`, with and without `--resume`, `asdlc task stop` and the task states do not break. | R12, the one change in `src/asdlc`: `fetch` tries again. R9 keeps `--resume` usable |
| Nothing that builds a task merges a pull request. | R3 (`building-a-task.R31`) and `unaccepted-work-on-main.R6`. `gh pr ready` is held only by wording (C8) |
| Two tasks may change the same file, and a conflict is resolved on the branch that merges second (decided in the generate-tasks spec). | Workers are not held back for sharing files; `building-a-task.R29` and R9. See C1 |
| Anything Claude loads lands with an eval case where it acts and one where it stays out. | R11, subject to C4 |
| It stays as close as it can to Anthropic's AI-native SDLC course, whose lesson on parallel sessions says "Each parallel task gets its own worktree", "Tasks that share files run in a single session, one after another." and "Each independent session knows nothing about the others, and the engineer steering them is the only thing they share." | Met in part: a worktree and a fresh context each (R1, R2). Not met: tasks that share files are not run one after another (C1), and workers are not independent sessions (C2) |
| The same lesson says "A subagent runs inside a single session as a scoped helper with its own context window and tool limits and suits jobs that recur in multiple tasks, such as verifying the app runs as expected." | Not met: here subagents do the building (C2) |

## Open questions from intent

### Q1: Does the person name the tasks, or can they ask for whatever is ready?
- answer: carried

To C5.

### Q2: Is there a limit on how many tasks are built at once?
- answer: carried

To C5.

### Q3: When one task is asked for, is it built in the person's session as today, or given to something fresh as well?
- answer: carried

To C5.

### Q4: Does the person need to watch and steer each task while it is built?
- answer: carried

To C2.

### Q5: What else must not break?
- answer: carried

To C6.

### Q6: How will the requester judge that it worked?
- answer: carried

To C9.

### Q7: What is pull request #154 to this intent?
- answer: carried

To C10.

### Q8: Is one request enough to start every task in it?
- answer: carried

To C8.

### Q9: Does a task of size 8 still stop after its plan until a person has read it?
- answer: answered

Yes, from the requirements in force: `building-a-task.R20` and `building-a-task.R26` are not replaced, and hold for a worker.

### Q10: Must each task have a worktree of its own, or is it enough that tasks do not disturb one another?
- answer: carried

To C5.

### Q11: Can an eval case show this working?
- answer: carried

To C4. It is not known until it is tried.

## Areas of concern

### C1: Tasks that share files: the course runs them one after another, and an earlier decision lets them conflict
- owner: Bruk Habtu

The intent holds both "Tasks that share files run in a single session, one after another." and "Two tasks may change the same file, and a conflict is resolved on the branch that merges second". Both cannot hold for two tasks asked for at once that change one file: they are either built one after another in one session, or built side by side and reconciled at the second merge. The first would also give one of them a context holding the other's work, against the outcome that each task is built by something given that task alone. Proposed: keep the generate-tasks decision, build them side by side, and accept the conflict.

### C2: Workers are subagents, and the course has independent sessions do the building
- owner: Bruk Habtu

There is one place to ask and to read results, but the person can steer a worker much less than a session. The other way is a session for each task (`claude --bg` with `--worktree`), not tried here. Proposed: workers, which the intent's constraint on a worker agent points to.

### C3: A worker that dies keeps its branch, and worktrees stay on disk
- owner: Bruk Habtu

A worker cut off by its turn limit, a crash or a closed session does not detach. Its task reads as claimed, perhaps with uncommitted work. R10 is the way back, by hand. Every worktree that made a commit stays until Claude Code's sweep, which keeps one with uncommitted files or unpushed commits, or until the person removes it.

### C4: A trial may show the design cannot be built or cannot be judged
- owner: Bruk Habtu

Not known: whether a worker's worktree can be made inside an eval run, whether a subagent there can run `task start` and `task stop`, whether the skill preloads, and whether graders see a worker's calls. An eval run is not interactive, so no case can show that a worker is kept from launching as a teammate. `git worktree add` is refused inside an eval run (building-a-task spec C8). Proposed: try these before building, and bring a failure back to the owner. R11 is not met by a case that starts no worker.

### C5: Who chooses, how many, one task, and worktrees
- owner: Bruk Habtu

Four decisions of the owner's, with what is proposed for each. Q1: the person names the tasks, which keeps `building-a-task.R23`. Q2: at most three, as R4 says, a number nobody has measured. Q3: one task is built in the session, so it gets a fresh context only when the person opens a session for it. Q10: each worker has a worktree of its own, as R2 says, which follows the course's line and the building-a-task intent. Merging this spec with R2 and R4 unchanged accepts Q10 and Q2.

### C6: Builders share a clone, a machine and whatever the checks use
- owner: Bruk Habtu

Workers fetch and push in one clone at once, and every worker runs the checks at once. R12 covers the fetches. What happens to a check's processes when the Bash call that runs `task stop` times out, or the worker is stopped, is not known. A repository whose checks share a port or a database can fail for no fault of the change (R7). A worktree lacks untracked and ignored files, so a repository that needs an ignored file has to list it in `.worktreeinclude`. What else must not break is the owner's to say.

### C7: What one request spends is bounded only roughly
- owner: Bruk Habtu

Each worker has a limit on its turns and on its tries, and there is no limit in money or tokens. Three workers (R4), 80 turns and three tries (R7) are written as requirements, none of them measured, and merging accepts them.

### C8: Workers publish with less of the person's attention
- owner: Bruk Habtu

`task start` is not pre-approved, and by Claude Code's documentation a preloaded skill's `allowed-tools` does not carry into an agent. In a mode that asks, each worker's prompts arrive in the one session. In one that does not, workers claim, push and open pull requests with no prompt. Only wording stops a worker running `gh pr ready`, so `ready` can be wrong when a worker breaks it; refusing it in the gate is code and is not in this spec. Proposed: naming the tasks starts them, with no new grant or guard, and the reviewer reads the checks' comment and not the `ready` mark.

### C9: How success is judged is not known
- owner: Bruk Habtu

Proposed: two ready tasks of a real intent in this repository, asked for in one session, give two pull requests with their checks' output, the main checkout is left as it was, and one can then be picked up with `--resume`.

### C10: Pull request #154 builds ready tasks side by side too
- owner: Bruk Habtu

It is open. It is a workflow under `.claude/workflows/`, not part of the plugin, and builds in clones. Proposed: a stopgap until this lands, then decide whether it keeps that part. If it is meant to meet this intent instead, most of this spec goes.
