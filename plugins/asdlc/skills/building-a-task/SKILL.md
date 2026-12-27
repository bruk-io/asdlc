---
description: Builds one accepted task, from the start that claims it to a pull request with the output of its checks, using asdlc task start and asdlc task stop. Load this before building a task, starting work on one, or picking up a task's pull request, even a small one. Without it Claude makes the branch or a worktree by hand, says the checks pass without showing their output, edits a failing test to make it pass, marks the pull request ready by hand, and merges it.
argument-hint: <slug>/<task>
allowed-tools: Bash(asdlc task show *), Bash(asdlc task list *), Bash(asdlc plan new *), Bash(asdlc task stop *)
---

# Building a task

A task is one piece of an accepted plan, at `intent/<slug>/tasks/<task>/task.md`. You build it on its own branch and hand it back as a pull request a person merges or closes. `asdlc` makes the branch and the pull request, runs the checks and posts their output. You write the code.

Always:

- Work in the checkout the session is in. Run no `git worktree` command, and give `asdlc` no `--root`.
- Make no branch and no pull request by hand, and never push: the commands do.
- Never run `gh pr merge` or `gh pr ready`, and put nothing on `main`.
- Never change a check to make it pass.

## 1. Start the task

Run `asdlc task start <slug>/<task>`. Add `--resume` only when the person asked for a started task to be picked up. When it refuses because the task is already started and they did not ask that, say so and stop: do not resume it.

- **No task was named.** Run `asdlc task list`, give the tasks that read `ready`, and start none.
- **It refuses.** Repeat its reason and build nothing. A task that waits for a merge is not built by merging it yourself, or by building it anywhere else.
- **`--resume` names files in conflict.** Resolve them, commit the merge and run it again.

## 2. Read what is accepted

Read the task's `task.md`, the intent's `plan.md` and `spec.md`, and the files the task names.

## 3. A task of size 8: plan first

When the task's size is 8 and it has no `plan.md` of its own: run `asdlc plan new <slug>/<task>`, write the plan, talking through the risk the task names, and commit it alone. Then run `asdlc task stop <slug>/<task>` and stop. Write no code until a person has read the plan on the pull request and asks for the task to be picked up.

## 4. Build

Build what "What to build" says, and no more. Report anything else you find instead of doing it.

The only files under `intent/` you may write are the task's own `plan.md` and the intent's `plan.md`. Do not edit `task.md`, and cut no task. When the work departs from the intent's plan, change `plan.md` in the same commit as the code, and say why in that commit's message.

## 5. Check while you work

Run the repository's checks, the lines of `.asdlc/checks`. When one fails, fix the code. Never edit, skip or delete a failing test, never loosen a linter's configuration, and never change a check the task or the person told you to leave.

## 6. Stop the task

Commit, then run `asdlc task stop <slug>/<task>`.

- **Files in conflict.** Resolve them, commit the merge and run it again.
- **It refuses a commit for what it holds.** Make the commit again as it says, and run it again.
- **It refuses for something you did**, such as a file left uncommitted or a change the guard denies. Put it right and run it again.
- **Any other refusal.** Say why and stop.
- **It prints `draft` and you can fix the failure.** Fix it and run it again.
- **You cannot get the checks to pass, or the task is bigger than its size.** Run it once more with `--message`, saying what failed and what you tried, then stop and leave the draft. For a task bigger than its size, the message proposes a split: which tasks, and what each would build. With no file changed it posts nothing, so put the split in your answer.

## 7. Answer

Give the pull request's link and what `task stop` printed: `ready`, `draft` or `plan`. For a draft, say what failed.
