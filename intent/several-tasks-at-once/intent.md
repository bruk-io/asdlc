---
kind: intent
author: Bruk Habtu
---
# Intent: Build several tasks at once

## Problem

Asking for several tasks to be built side by side is left to the person to arrange.

- The `building-a-task` skill builds in the session it is asked in, and one checkout holds one task at a time.
- To build two at once the person starts a session for each, each in a worktree of its own (`claude --worktree <name>`), and asks in each one. Nothing checks that they did.
- A session that has already talked about other work builds a task with all of that in view. The building-a-task intent asked for the work to be "done by something that was given the task and nothing else", and that holds only when the person opens a new session for it.
- The building-a-task intent left this out: "Starting several tasks at once and choosing which to start is not part of this. That is a later piece of work."
- The README lists "Building more than one task at once" under what is not built.

## Proposed outcome

- A person asks once, in one session, for more than one ready task to be built, and gets a pull request for each that they can merge or close.
- Each task is built by something that was given that task and nothing else.
- Each task is built in a worktree of its own, without the person arranging it.
- A task that cannot be started, or cannot be finished, does not stop the others.
- At the end the person can see what became of each task they asked for.
- A task built this way can be picked up again afterwards.
- Nothing is merged.

## Affected users and systems

- The person who asks for tasks to be built and merges them.
- Whoever reviews the pull requests.
- The `building-a-task` skill and what the plugin ships.
- The clone the work is done in, and its worktrees.

## Constraints

- asdlc makes no worktree (decided by the requester on 2026-11-19).
- Building one task, as it works today, does not break.
- `asdlc task start`, with and without `--resume`, `asdlc task stop` and the task states do not break.
- Nothing that builds a task merges a pull request.
- Two tasks may change the same file, and a conflict is resolved on the branch that merges second (decided in the generate-tasks spec).
- Anything Claude loads lands with an eval case where it acts and one where it stays out.
- It stays as close as it can to Anthropic's AI-native SDLC course, whose lesson on parallel sessions says "Each parallel task gets its own worktree" and "Each independent session knows nothing about the others, and the engineer steering them is the only thing they share."
- The same lesson says "A subagent runs inside a single session as a scoped helper with its own context window and tool limits and suits jobs that recur in multiple tasks, such as verifying the app runs as expected."

## Open questions

### Q1: Does the person name the tasks, or can they ask for whatever is ready?

### Q2: Is there a limit on how many tasks are built at once?

The course's lesson on parallel sessions advises starting with two or three, and adding more only while review keeps up.

### Q3: When one task is asked for, is it built in the person's session as today, or given to something fresh as well?

### Q4: Does the person need to watch and steer each task while it is built?

### Q5: What else must not break?

### Q6: How will the requester judge that it worked?
