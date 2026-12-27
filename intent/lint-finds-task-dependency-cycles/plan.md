---
kind: plan
---
# Plan: Tasks that depend on each other in a cycle pass lint

## Files that change

- src/asdlc/domain/lint.py
- tests/domain/test_lint.py

## Order of work

### Step 1: Lint reports each group of tasks that wait on each other
- delivers: R1, R2, R3

In `src/asdlc/domain/lint.py`, add a pure private function that takes one intent's tasks as a mapping from task folder name to the names under its `depends`, and returns the groups that wait on each other. It follows only names that are keys of the mapping and are not the task's own, so an unknown name and a self-dependency never make or lengthen a cycle. For each task, collect every task it can reach. Two tasks are in one group when each reaches the other, so cycles that share a task come out as one group (the decision under C1). Return only groups of two or more, each once, with its names sorted, and the groups in the order of their first name. Walk with an explicit stack, not recursion, so a very long chain cannot hit Python's recursion limit.

In `lint`, after the loop over `tasks` that reports the `depends` finding for a name that is not another task of the intent, call the function once for each intent that has tasks. Build the mapping from `task.task` and `listed(task, "depends")`. For each group, add one finding with the rule `depends` on the `task.md` of the group's first task, with a message that lists the group's tasks in order and says that they wait on each other, for example `01-a, 02-b wait on each other: their depends make a cycle`. Leave the existing `depends` finding as it is. `about` needs no change, since the finding's path is under `intent/<slug>/`.

In `tests/domain/test_lint.py`, add unit tests on plain data, built with the `task` and `library` helpers the file already uses, with a plan whose step every task cites so that no other rule fires. Assert the path, the rule and the names in the message for:

- a cycle of two, and a longer one;
- two separate cycles in one intent, and two where a task of one depends on a task of the other, each giving two findings;
- two cycles that share a task, giving one finding that names all their tasks;
- a task that only depends on a task in a cycle, which is not named;
- a chain, and two tasks that both depend on a third while a fourth depends on both, giving no finding;
- `about` with the intent's slug, which keeps the finding.

`asdlc task new`, task states and the guard do not change. Finish with `just check`.

## Risks

- A false finding would stop `asdlc document check` on documents already accepted. The check is run on the worked example and on this repository's documents before the step is done.
- There is one step, and its riskiest part is the grouping: following a dependency in one direction only would name a task that merely depends on a cycle (R2), or split cycles that share a task. The tests for those two cases cover it.
- C1 was decided by an agent in the owner's place: one finding for each group. The finding therefore does not show which dependency to remove. If the owner wants one finding for each cycle instead, the spec changes first, and then the grouping, the message and the shared-task test.

## Proof

- R1: the tests in `tests/domain/test_lint.py` for a cycle of two, a longer one, separate cycles, cycles that share a task, and `about` with the slug. Also, by hand in a scratch repository with two tasks that depend on each other, `uv run asdlc document check --root <scratch>` and the same with the intent's slug each print one `depends` finding and exit 1.
- R2: the tests in `tests/domain/test_lint.py` for a task that only depends on a cycle, and for two cycles joined only one way, where each finding names its own tasks.
- R3: the tests in `tests/domain/test_lint.py` for a chain and for the shared dependency with a fourth task on top. `uv run asdlc document check` and `uv run asdlc document check --root examples/claims` print nothing, and `just check` passes.
