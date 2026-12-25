---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 3
---
# Task: Lint reports each group of tasks that wait on each other

## What to build

Step 1 of the plan: `asdlc document check` reports tasks that depend on each other in a cycle. Today a cycle passes lint and none of its tasks can become ready.

In `src/asdlc/domain/lint.py`, add a pure private function that takes one intent's tasks as a mapping from task folder name to the names under its `depends`, and returns the groups that wait on each other.

- It follows only names that are keys of the mapping and are not the task's own, so an unknown name and a self-dependency never make or lengthen a cycle.
- For each task it collects every task it can reach. Two tasks are in one group when each reaches the other, so cycles that share a task, directly or through other cycles, come out as one group (the decision under the spec's C1).
- It returns only groups of two or more, each once, with names sorted, and the groups in the order of their first name.
- It walks with an explicit stack, not recursion, so a very long chain cannot hit Python's recursion limit.

In `lint`, after the loop over `tasks` that reports the `depends` finding for a name that is not another task of the intent, call the function once for each intent that has tasks, building the mapping from `task.task` and `listed(task, "depends")`. For each group, add one finding with the rule `depends` on the `task.md` of the group's first task, with a message that lists the group's tasks in order and says they wait on each other, for example `01-a, 02-b wait on each other: their depends make a cycle`. Leave the existing `depends` finding as it is. `about` needs no change, since the finding's path is under `intent/<slug>/`.

In `tests/domain/test_lint.py`, add unit tests on plain data, built with the `task` and `library` helpers the file already uses, with a plan whose step every task cites so that no other rule fires. Assert the path, the rule and the names in the message for:

- a cycle of two, and a longer one;
- two separate cycles in one intent, and two where a task of one depends on a task of the other, each giving two findings;
- two cycles that share a task, giving one finding that names all their tasks;
- a task that only depends on a task in a cycle, which is not named;
- a chain, and two tasks that both depend on a third while a fourth depends on both, giving no finding;
- `about` with the intent's slug, which keeps the finding.

`asdlc task new`, task states and the guard do not change.

## Done when

- A cycle of two tasks and a longer one each give one `depends` finding, on the `task.md` of the first task by folder name, naming the cycle's tasks in order.
- Two cycles in one intent with no shared task, including where one depends on the other, give two findings, each naming only its own tasks.
- Cycles that share a task give one finding naming all their tasks.
- A task that only depends on a task in a cycle is not named.
- A chain, and a shared dependency with a fourth task on top, give no finding.
- An unknown name or a self-dependency gives only the finding it gave before.
- `about` with the intent's slug keeps the cycle finding.
- The tests above are in `tests/domain/test_lint.py`.
- In a scratch repository with two tasks that depend on each other, `uv run asdlc document check --root <scratch>`, bare and with the intent's slug, each prints one `depends` finding and exits 1.
- `uv run asdlc document check` and `uv run asdlc document check --root examples/claims` print nothing.
- `just check` passes.
