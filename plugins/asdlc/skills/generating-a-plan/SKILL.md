---
description: Turns an accepted spec into its plan - plan.md on its own branch, as a pull request a person merges or closes - with the files that change, an order of work whose steps say which requirements they deliver, the risks, and the proof for each requirement. Load this before writing, drafting or revising the plan for an intent, and when someone asks how an accepted spec will be built or in what order. Without it Claude plans before the spec is merged, lists files that do not exist, leaves a requirement no step delivers, decides questions the spec deliberately left open, and writes steps only someone who saw the conversation could follow.
allowed-tools: Bash(asdlc branch new *) Bash(asdlc plan new *) Bash(asdlc requirement list *) Bash(asdlc document check *) Bash(asdlc branch check *)
---

# Generating a plan

A plan says how an accepted spec gets built: which files change, in what order, what could go wrong, and how each requirement will be shown to be met. It is `intent/<slug>/plan.md` on the branch `plan/<slug>`, and it is accepted when a person merges its pull request. It is written only after its spec is on `main`.

You write the words. `asdlc` makes the file, its path, its frontmatter and its branch.

Work in this order.

## A first plan, or a revision

A plan may exist already, so look first. Here `<main>` is `origin/main` when there is a remote, and `main` when there is none. A draft is a version of the plan on `plan/<slug>` that has not been merged. This is about an intent's plan only: a task's own plan is edited on the task's branch, not here.

1. When there is a remote, run `git fetch --prune`.
2. See whether `intent/<slug>/plan.md` is on `<main>`.
3. See whether the branch `plan/<slug>` exists, locally or on the remote.
4. For each of the two that exists, see which commits it holds that `<main>` lacks: `git log --oneline <main>..<that branch>`.
5. When there is a remote, run `gh pr list --head plan/<slug> --state all --json number,state,url,commits`. When `gh` cannot answer, stop and say so.

Then take the one that holds:

- **A first plan.** The plan is not on `<main>` and there is no branch. Go to step 1, and follow the steps as they are written.
- **A draft.** The branch exists, and one of these holds: the plan is not on `<main>`; the branch has an open pull request; or it holds commits `<main>` lacks and no merged or closed pull request of it lists its newest commit. Run `git switch plan/<slug>`. Then, only when the remote has the branch, run `git merge --ff-only origin/plan/<slug>`. When that fails, stop and say so. Run no `git pull`, and never force a push.
- **Accepted, with no draft and no branch.** Run `asdlc branch new plan/<slug>`.
- **Accepted, with a branch left over.** The plan is on `<main>`, the branch exists and it is not a draft. When `<main>` holds every commit of the branch, local and remote:
  1. Run `git switch --detach <main>`. `git branch -d` judges a branch with no upstream by what is checked out.
  2. If there is a local branch, run `git branch -d plan/<slug>`. Never use `-D`, and leave the remote branch.
  3. Run `asdlc branch new plan/<slug>`.

  When git refuses the delete, or `<main>` lacks a commit of the branch, stop. Say where the branch is and that it holds commits `main` does not, and leave it to the person.

A draft and an accepted plan are revisions. For a revision:

- Never run `asdlc plan new`. Edit `intent/<slug>/plan.md` and leave its frontmatter alone.
- Every step keeps its number, and a new one takes the next. The pull request says which tasks were cut from the old text.
- Then follow steps 2 to 7. The draft is shown and accepted before any commit or push.
- In step 5, fix what is wrong in the plan. A finding that only another document can clear, such as `coverage` for a new step that no task was cut from, in a plan that has tasks, is left, and the pull request names it. Change no other document.
- In step 7, push with `git push -u origin plan/<slug>`. An open pull request for the branch takes the commit; otherwise open one. Never merge or approve it.

## 1. Start the plan with the command

Run `asdlc plan new <slug>`. It makes the branch `plan/<slug>`, writes the file from its template and prints the file's path. That path starts at the repository's root, where you ran the command, not at this skill's folder.

When the command says the spec is not on `main` yet, stop. Tell the person which pull request has to be merged first, and do nothing else. A plan is built on an accepted spec, and the merge is the acceptance. Never make the file or the branch by hand, never merge the spec yourself, and never write the plan somewhere else to get round it.

## 2. Read what is accepted

Read `intent/<slug>/intent.md` and `intent/<slug>/spec.md`, all of both. Note each requirement, each area of concern, and each question the spec carried.

Run `asdlc requirement list`, without `--all`, to see which of the spec's requirements are in force: they are the ids listed that start with `<slug>.`. A requirement of the spec that it does not list was replaced or retired, or its intent is closed.

## 3. Read the code

Read every file the spec's design names, and the tests that cover them. Find out how this repository runs its checks. The plan names files that are there and commands that work, so look before you write either.

## 4. Write the body

Edit the file the command wrote. Leave its frontmatter alone and replace every `<placeholder>`.

- **Files that change.** One `- path` to a line, each from the repository's root. A file that exists is one you have read, and has nothing after its path. A file that does not exist yet has `(new)` after it. List the tests too, and the files of a step that waits. Leave out a file the work reads and does not change.
- **Order of work.** One `### Step <n>: <one piece of the work>` each, numbered from 1, in the order they will be built.
  - A step that delivers requirements has `- delivers: R1, R2` on the line under its heading: one line, the ids separated by commas.
  - Every requirement of the spec that is in force is on some step's `- delivers:` line.
  - A step may be groundwork that delivers no requirement by itself. It has no `- delivers:` line, and its text says what it prepares and which later step needs it.
  - Under each heading, say what changes and in which files. Name the functions, the files and the commands. Someone who has the repository and this plan, and never saw the conversation, has to be able to start on any step.
- **A step that waits on a carried question.** When a requirement cannot be built until a question the spec carried is answered, keep the step and its `- delivers:` line. Say which area of concern it waits on, by its number, and put it after the steps that do not wait. Do not decide the question, and do not plan the work as if it were decided. Write `- intent: <child>` on a step only when that child intent is already on `main`.
- **Risks.** What could break, and which step is the riskiest. Name each area of concern in the spec that the work can run into, by its number, `C<n>`, so a reader can find it there.
- **Proof.** For each requirement of the spec that is in force, by its id, the check that will show it is met: a test and the file it is in, a command and what it prints, or what a person looks at.

## 5. Check it

Run `asdlc document check <slug>`. It prints nothing when the plan is well formed and every requirement in force is delivered. Fix whatever it prints.

## 6. Show the draft and apply corrections

Show the body in the conversation exactly as the file has it, and ask whether it is right. Point out each step that waits on a concern. Change what the person corrects and show it again.

Commit nothing and push nothing until they say it is right.

## 7. Commit, push, open the pull request, and stop

When they accept the draft:

1. Commit `intent/<slug>/plan.md` and nothing else. The subject is `Plan: <title>`.
2. Run `asdlc branch check`. It prints nothing when the branch changes only that file. If it prints anything, undo the other changes.
3. Push the branch and open a pull request against `main`, titled `Plan: <title>`.
4. Give the person the pull request's link and stop.

Never merge it, and never approve it. Merging is how a person accepts the plan. Do not cut tasks and do not start building: both wait for the merge.
