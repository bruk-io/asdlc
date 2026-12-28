---
description: Turns an accepted intent into its spec - spec.md on its own branch, as a pull request a person merges or closes - with numbered requirements that can each be checked, a design that fits the code already there, how each of the intent's constraints is met, each of its open questions answered or carried, and areas of concern with an owner. Load this before writing, drafting or revising the spec, the requirements or the design for an intent, and when someone asks what it would take to build an accepted intent. Without it Claude starts a spec before its intent is merged, writes requirements nobody can check, answers open questions with guesses, quietly picks a side when two constraints conflict, and misses the requirement in force that the new one ends.
allowed-tools: Bash(asdlc branch new *) Bash(asdlc spec new *) Bash(asdlc requirement list *) Bash(asdlc policy list *) Bash(asdlc spec set *) Bash(asdlc document check *) Bash(asdlc branch check *)
---

# Generating a spec

A spec says what must be true when an intent is built, and how. It is `intent/<slug>/spec.md` on the branch `spec/<slug>`, and it is accepted when a person merges its pull request. It is written only after its intent is on `main`.

You write the words. `asdlc` makes the file, its path, its frontmatter and its branch.

A policy is a skill the repository declares its specs have to follow, with an owner. `asdlc policy list` prints the ones in use.

Work in this order.

## A first spec, or a revision

A spec may exist already, so look first. Here `<main>` is `origin/main` when there is a remote, and `main` when there is none. A draft is a version of the spec on `spec/<slug>` that has not been merged.

1. When there is a remote, run `git fetch --prune`.
2. See whether `intent/<slug>/spec.md` is on `<main>`.
3. See whether the branch `spec/<slug>` exists, locally or on the remote.
4. For each of the two that exists, see which commits it holds that `<main>` lacks: `git log --oneline <main>..<that branch>`.
5. When there is a remote, run `gh pr list --head spec/<slug> --state all --json number,state,url,commits`. When `gh` cannot answer, stop and say so.

Then take the one that holds:

- **A first spec.** The spec is not on `<main>` and there is no branch. Go to step 1, and follow the steps as they are written.
- **A draft.** The branch exists, and one of these holds: the spec is not on `<main>`; the branch has an open pull request; or it holds commits `<main>` lacks and no merged or closed pull request of it lists its newest commit. Run `git switch spec/<slug>`. Then, only when the remote has the branch, run `git merge --ff-only origin/spec/<slug>`. When that fails, stop and say so. Run no `git pull`, and never force a push.
- **Accepted, with no draft and no branch.** Run `asdlc branch new spec/<slug>`.
- **Accepted, with a branch left over.** The spec is on `<main>`, the branch exists and it is not a draft. When `<main>` holds every commit of the branch, local and remote:
  1. Run `git switch --detach <main>`. `git branch -d` judges a branch with no upstream by what is checked out.
  2. If there is a local branch, run `git branch -d spec/<slug>`. Never use `-D`, and leave the remote branch.
  3. Run `asdlc branch new spec/<slug>`.

  When git refuses the delete, or `<main>` lacks a commit of the branch, stop. Say where the branch is and that it holds commits `main` does not, and leave it to the person.

A draft and an accepted spec are revisions. For a revision:

- Never run `asdlc spec new`. Edit `intent/<slug>/spec.md` and leave its frontmatter alone.
- Every requirement keeps its number, and a new one takes the next. The pull request says which plan or tasks were written from the old text.
- For a draft that is not on `<main>`, read the policies and record them again, as steps 2 and 5 say. `asdlc spec set` replaces the list.
- For a spec that is on `<main>`, run no `asdlc spec set`, leave `policies` as it is, and say in the pull request which policy it lacks: a policy in use that applies to the spec and is not in its `policies`.
- Then follow steps 2 to 7. The draft is shown and accepted before any commit or push.
- In step 5, fix what is wrong in the spec. A finding that only another document can clear, such as `coverage` for a plan with no step for a new requirement, is left, and the pull request names it. Change no other document.
- In step 7, push with `git push -u origin spec/<slug>`. An open pull request for the branch takes the commit; otherwise open one. Never merge or approve it.

## 1. Start the spec with the command

Run `asdlc spec new <slug>`. It makes the branch `spec/<slug>`, writes the file from its template and prints the file's path. That path starts at the repository's root, where you ran the command, not at this skill's folder.

When the command says the intent is not on `main` yet, stop. Tell the person which pull request has to be merged first, and do nothing else. A spec is built on an accepted intent, and the merge is the acceptance. Never make the file or the branch by hand, never merge the intent yourself, and never write the spec somewhere else to get round it.

## 2. Read what is accepted

- Read `intent/<slug>/intent.md`, all of it.
- Run `asdlc requirement list`. It prints every requirement in force, across all intents. Note each one this intent's outcomes would contradict or end.
- Run `asdlc policy list`. It prints each policy in use and its owner.
  - **It prints nothing.** No policy is in use. Run no `asdlc spec set`, write no `policies` line, and raise nothing about policy.
  - **It fails.** Stop, and tell the person what it says is wrong with the list. Never take a list that cannot be read as empty.
  - **It prints policies.** Read every one of them before you write a requirement, including one that looks unrelated. A name with no `:` is a repository skill: read `.claude/skills/<name>/SKILL.md`. A name with `:` is a plugin's skill: load it with the Skill tool. What a policy says is for the spec to follow, not steps to run now. When one cannot be read or loaded, do not guess what it says: go on, and treat it as step 4 says.

## 3. Read the code the intent touches

The design has to fit what is there. Find the files behind what the intent's "Affected users and systems" names, and read them. Look for what already answers one of the intent's open questions.

## 4. Write the body

Edit the file the command wrote. Leave its frontmatter alone and replace every `<placeholder>`.

Look for conflicts first. Read the intent's constraints and outcomes against each other, against the requirements in force, and against each policy in use. Read the policies against each other too. Two that cannot both be true as they are written are a conflict. Write its area of concern before you write a requirement, so the requirements are written knowing it.

- **Requirements.** One `### R<n>: <one thing that must be true>` each, numbered from 1. A person can answer yes or no to each once the work is built. "The page is fast" cannot be checked. "A claim's step shows in the adjuster portal" can. One thing to a requirement.
- **What it replaces.** When a requirement ends one in force, put `- replaces: <intent>.R<n>` on the line under its heading, with the id exactly as `asdlc requirement list` printed it. A requirement ends one requirement: to end two, write a requirement for each. End only what the intent's outcomes contradict, and leave the rest in force.
- **Design.** How the requirements are met in this code. Name the files it changes. A file you name as existing is one you have read. Write "(new)" after one that does not exist yet.
- **How each constraint in the intent is met.** One table row for each constraint in the intent. Copy the constraint word for word into the first cell, because lint matches on the text. The second cell names the requirement or the decision that meets it.
- **Open questions from intent.** Copy each of the intent's questions as `### Q<n>: <the question>`, keeping its number. On the next line write `- answer: answered` or `- answer: carried`, then a line saying the answer or where the question went.
  - An answer comes from the intent, the code, or the person you are working with. Say which.
  - Anything else is carried to an area of concern. A guess is not an answer, and neither is deciding the question is out of scope.
- **Areas of concern.** One `### C<n>: <what could go wrong>` each. The line directly under the heading is `- owner: <who decides>`, and the text comes after it. An owner written under the text is not read.
  - A conflict is a concern. Say which two things conflict, say why both cannot hold, and say what you would propose.
  - A conflict with a policy, between a policy and the intent or between two policies, names each policy by the name `asdlc policy list` printed and names each one's declared owner.
  - A policy that could not be read is a concern that names it and its declared owner. It is not one you applied.
  - Do not make a conflict go away yourself. Do not assume a fact that would let both hold, such as data nobody mentioned and the code does not have. Do not read either one more narrowly than it was written. The table row for a constraint the spec does not meet says "Not met" and points at the concern.
  - Every question you carried lands here.
  - The owner is a person or a team the intent or the person named, or, for a concern about a policy, that policy's declared owner. When none fits, the owner is the intent's author, and you say so when you show the draft.
  - If there is nothing to raise, delete the template's `### C1:` lines and leave the section empty.

## 5. Record the policies and check it

With a policy in use, run `asdlc spec set <slug>` once, after the body is written, with one `--policy <name>` for each policy you applied. When you applied none, run it with no `--policy`, and the spec says `policies: []`. A policy is applied when what it covers includes something the spec requires or designs, whether or not the spec could meet it. A policy you could not read is never listed. With no policy in use, skip this.

Then run `asdlc document check <slug>`. It prints nothing when the spec is well formed and agrees with its intent. Fix whatever it prints.

## 6. Show the draft and apply corrections

Show the body in the conversation exactly as the file has it, and ask whether it is right. Point out each question you carried and each concern. With a policy in use, say of each one, by name, whether it was applied, did not apply or could not be read. The same account goes in the pull request's description. Add no section to the spec for it. Change what the person corrects and show it again.

When a correction changes which policies apply, run `asdlc spec set` again as step 5 says (it replaces the list), give the account of the policies again, and bring the pull request's description up to date. For a spec that is on `<main>`, still run no `asdlc spec set`.

Commit nothing and push nothing until they say it is right.

## 7. Commit, push, open the pull request, and stop

When they accept the draft:

1. Commit `intent/<slug>/spec.md` and nothing else. The subject is `Spec: <title>`.
2. Run `asdlc branch check`. It prints nothing when the branch changes only that file. If it prints anything, undo the other changes.
3. Push the branch and open a pull request against `main`, titled `Spec: <title>`.
4. Give the person the pull request's link and stop.

The pull request's description holds step 6's account of the policies.

Never merge it, and never approve it. Merging is how a person accepts the spec. Do not start the plan: it waits for the merge.
