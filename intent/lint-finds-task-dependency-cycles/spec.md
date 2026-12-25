---
kind: spec
---
# Spec: Tasks that depend on each other in a cycle pass lint

## Requirements

### R1: `asdlc document check` reports tasks that depend on each other in a cycle

Cycles of two tasks or more, however long. It exits 1, both bare and when given the intent's slug. Cycles joined by shared tasks, directly or through other cycles, are one group (C1). Where one intent has several groups, each is reported.

### R2: The report names the tasks in the cycle, and no other task

A task that depends on a task in a cycle, and that nothing in the cycle depends on, is not named. The tasks of one group are named together (C1).

### R3: Tasks whose dependencies have no cycle get no finding about a cycle

This includes chains, and two tasks that both depend on a third while a fourth depends on both.

## Design

`lint` in `src/asdlc/domain/lint.py` already reads each task's `depends` and reports a name that is not another task of the intent, which covers a task that depends on itself. That finding stays as it is.

It gains one more check, a pure function over the same documents. For each intent, it follows `depends` from task to task, using only the names that are other tasks of that intent. Tasks that can each reach every other that way form one group, and each group of two or more is one finding. An unknown name or a self-dependency therefore never makes or lengthens a cycle.

The finding has the rule `depends`. It is on the `task.md` of the group's first task by folder name, and its message lists the group's tasks in that order and says that they wait on each other. That path is under `intent/<slug>/`, so `asdlc document check <slug>` shows it with no change to `about`.

`asdlc task new`, task states and the guard do not change.

The tests are unit tests on plain data in `tests/domain/test_lint.py`: a cycle of two, a longer one, two separate ones, one of which depends on the other, two that share a task, a task that only depends on a cycle, and dependencies with no cycle.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The documents in the worked example and already on main still pass `asdlc document check`. | R3: only a real cycle is a new finding. The check is run on the worked example and on this repository's documents when the work is built. |
| Lint reads files only. | The design: the check uses only the `depends` of the documents `lint` is already given, with no git and no GitHub. |

## Open questions from intent

## Areas of concern

### C1: Cycles that share a task are reported as one
- owner: Bruk Habtu

The intent says the report says which tasks make up the cycle. When `01` and `02` depend on each other, and so do `02` and `03`, there are two cycles. This spec proposes one finding naming all three, because it stays short however many cycles cross and every task it names is in a cycle. The cost is that it does not show which dependency to remove. The other choice is one finding for each cycle with its tasks in dependency order.

**Decided 2026-12-25 by an agent in the owner's place:** one finding for each group of cycles joined by shared tasks.

Reason: every task it names is in a cycle of that group, which is what the intent asks for, and the number of findings cannot grow past the number of tasks however the cycles cross.

Not taken: one finding for each cycle with its tasks in dependency order, which shows which dependency closes it but can give very many findings when cycles cross.
