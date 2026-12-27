---
kind: spec
---
# Spec: intent new and task new move the checkout and then refuse an existing document

## Requirements

"The `new` commands" are `asdlc intent new`, `spec new`, `plan new`, with a slug or with `<slug>/<task>`, and `task new`. A command "refuses" when it says why on stderr, exits with a status other than 0 and writes no document.

### R1: When a `new` command refuses, the checkout is where it was before the command ran

It is on the same branch, or on the same commit when it was on no branch. This holds whatever the reason for the refusal, such as a document that exists, a `--step` that is not a step of the plan, or git not being able to make the commit that records the start of an intent.

### R2: A refused `new` command leaves no branch that it made

### R3: A refused `new` command keeps every local branch that was there before it, at the commit it was at

This holds for the branch the command switched to as well, when that branch was there already.

### R4: A `new` command that succeeds ends on the document's branch with the document written

### R5: A refused `new` command exits with the status it gives for that reason today, and says why

## Design

The four commands move the checkout through `_on_branch` in `src/asdlc/cli.py`, and can refuse after it has: `_start` when the document exists, `task new` when `--step` names no step of the plan, and `intent new` when `_record_start` cannot make its commit. A refusal that comes before the switch moves nothing and stays as it is.

The change is in `src/asdlc/cli.py`: each command puts the checkout back when it raises after the switch. Before the switch it notes where the checkout is (`git.position`) and whether the document's branch is there already (`git.has_branch`). When anything after that raises, `_put_back`, which `task start` already uses, switches back and deletes the branch only when this run made it. The same error is then raised again, so its status and message stand. One helper does this for all four commands, so a refusal added later, between the switch and the write, is covered too.

The other way is to decide every refusal before switching. It is not taken: whether the document exists is a question about the files as they are after the switch, so it would have to be worked out from the destination branch in git and from the uncommitted files that a switch carries over.

A refused command writes no document, so there is nothing of its own to remove before it switches back. When git will not switch back, `_put_back` warns, naming where the checkout was, and leaves the branch.

`asdlc intent close` uses `_on_branch` and `_start` too. It is not one of the commands the intent names, and no requirement here changes it.

No decision is added for `domain`: what is tried is git's own behaviour with a branch and a checkout. The proof is tests in `tests/test_cli.py`, which exists, on a real repository:

- an existing document, from `main`, with the document's branch there already and with it not;
- `task new` with a `--step` the plan has not got;
- `intent new` when git cannot tell who commits;
- a refusal on a checkout that is on no branch;
- a success, which the tests there already cover in part.

The intent `skills-can-revise-a-document` also asks that `spec new` and `plan new` leave the checkout where it was when the document exists. It has no spec yet. R1 meets that one outcome of it and nothing else in it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A `new` command that succeeds still ends on the document's branch with the document written. | R4 |
| A refusal keeps its exit status and says why. | R5 |

## Open questions from intent

The intent has none.

## Areas of concern
