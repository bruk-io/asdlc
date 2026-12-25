---
kind: spec
---
# Spec: A case drafted by eval new can be unpassable when main was merged into the pull request's branch

## Requirements

R1 and R2 are written on the answer proposed in C1, and R5 on the one proposed in C2. Merging this spec accepts both; another answer is a change to make before the merge.

Here a branch had main merged into it when one of its own merge commits (those in `<merge>^1..<merge>^2`) has a parent that is on the first-parent line of `<merge>^1` and is neither the commit `left_at` gives nor one before it. A branch that only merged another branch, such as the one it is stacked on, has no such parent.

### R1: A case drafted from a pull request whose branch had main merged into it starts at the newest commit of main that the branch holds

That is the one best common commit of the merge's two parents, as `git merge-base --all` gives it. It holds none of the branch's own commits that had not already reached main.

### R2: Such a case takes its grading files from the last commit of the pull request's branch

That commit is the merge's second parent. Changes that reached main after the branch last took it in are then not graded.

### R3: Such a case's `may_change` names every file that differs between its `from` and the last commit of the branch

With R1 and R2, laying those differences on `from` gives the branch's last commit, so the pull request's own change is within the case and meets its graded tests as the branch had them.

### R4: A case drafted from a pull request whose branch never had main merged into it is the same case as is drafted now

### R5: When a branch that had main merged into it has no one newest commit of main, `asdlc eval new` writes no case

The merge's two parents then have more than one best common commit. It says so on stderr, names those commits and exits 1, so there is no case to pay for a run of.

## Design

`asdlc eval new` gets `from` from `left_at` in `src/asdlc/io/git.py`, which gives the commit the branch's first commit was made on. It takes `may_change` and `grading` from `merge_changes`, which compares the merge commit with its first parent, and sets `graded_at` to the merge commit. So a branch that took main in part way starts before work that its graded tests can depend on.

- `src/asdlc/io/git.py` gains functions that give every best common commit of a merge's two parents, the parents of the branch's own merge commits, and the commits on the first-parent line of `<merge>^1` that `left_at`'s commit does not reach (`git rev-list --first-parent <merge>^1 ^<left_at>`). `merge_changes` is widened to give the changes between any two commits. `left_at` stays.
- `src/asdlc/domain/evals.py` decides, from what `left_at` and the new functions gave, which of three cases it is:
  - no parent of the branch's merge commits is among those commits of main: main was not merged in, and the case is drafted as now (R4), however many best common commits there are;
  - one is, and there is one best common commit: `from` is that commit and `graded_at` is the merge's second parent (R1, R2);
  - one is, and there is more than one best common commit: the refusal of R5.
- `src/asdlc/cli.py`, in `eval_new`, reads these, asks the domain, stops on the refusal, and otherwise reads the changes between the commits chosen and the `task.md` at `from`, and writes the case. For R4 the changes are still those from the merge's first parent to the merge.
- `tests/domain/test_eval_cases.py` covers the decision, `tests/io/test_git.py` the git calls, and `tests/test_cli.py` one drafting from a branch that had main merged in.
- `README.md` says where a drafted case starts.

`asdlc eval start` does not change. `make_copy` in `src/asdlc/io/evals.py` still fetches `from` and its history only.

A best common commit that differs from what `left_at` gives does not by itself show that main was merged in. On `main` at df090c9, both were tried on its 204 merges:

- 96 have a branch with no merge commit. Each has one best common commit, equal to what `left_at` gives.
- 100 have a branch that had main merged into it, as defined above. Each has one best common commit, and it differs from what `left_at` gives.
- 8 have a branch with a merge commit that never had main merged into it. 7 of them have a best common commit that differs from what `left_at` gives, among them pull requests #75 to #81, and 1 has one that is equal. All 8 are drafted as now.

For merge 15b5b25 (pull request #115), the best common commit is 6dd1786, the merge's first parent, and the three graded files the intent names pass at its second parent (76 tests). The case already in `.asdlc/evals/archive-branches.toml` starts at 6dd1786. `eval new` was not run.

No requirement in force is replaced. `measuring-asdlc.R10` says that `eval new` writes a case from a merged pull request, and that stays. The design under it says `from` is "the commit the pull request left `main` at", which this spec changes for a branch that had main merged into it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A case drafted from a pull request whose branch never had main merged into it is drafted as now. | R4, and the first of the three cases in the design. |
| A run's copy of the repository holds nothing later than `from`. | `make_copy` is unchanged. R1 moves `from` later for some cases, and the copy still ends there. |

## Open questions from intent

### Q1: Where should a case start when the branch's own diff does not apply to main without what was merged in, as with stacked pull requests?
- answer: carried

Where it should start is the owner's to decide. Carried to C1.

### Q2: Should a case that cannot be passed be refused, or drafted with a warning that names the files?
- answer: carried

Carried to C2.

## Areas of concern

### C1: Where a case starts after main was merged in is not decided
- owner: Bruk Habtu

Proposed: the newest commit of main that the branch holds (R1), with grading from the branch's last commit (R2). It holds whatever was merged in, a base branch's work included once that is on main. The cost is that the run starts from a repository newer than the one the work was begun on, which may already hold help the author did not have. Another answer changes R1 to R3. A branch that merged only the branch it is stacked on is drafted as now (R4), as the intent's first constraint asks; whether such a case can be passed was not tried.

### C2: Refuse, or warn and draft
- owner: Bruk Habtu

Proposed, and what R5 and the design are written on: refuse, write no file, and name the common commits. `eval new` already refuses when it cannot tell where a pull request started, and a warning can be missed before `eval start` spends money. A warning would leave the person a draft to correct by hand. The intent's question speaks of naming the files; with more than one common commit there is no start to work files out from. Warning and drafting instead changes R5 and the design, and has to say which commit the case starts at.

### C3: A case can still be impossible to pass for a reason git does not show
- owner: Bruk Habtu

R1 to R3 make the accepted answer reachable from `from`. They do not show that it passes: nothing runs the checks against it, and a case's checks come from today's `.asdlc/checks`, which the branch may never have met. Proposed: leave that out of this work. Running the accepted answer through the checks before a paid run would be a further requirement, and the owner may want it under the intent's second outcome.
