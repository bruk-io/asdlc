---
kind: task
step: 2
delivers: [R2, R3]
depends: [01-show-output-on-failure]
size: 3
---
# Task: Spike: What do 20 runs of just check show on a loaded machine?

## What to build

This is step 2 of the plan up to the fix. The question: in 20 runs in a row of `just check` on a loaded machine, does a test fail that passes on the same commit on the idle machine, and if so, what does its failure show? A fix, and the 20 runs on a commit that holds it, are the rest of the step. They cannot be sized until this is answered, and are cut once it is, if there is a fix to make.

It is work on one machine over time. It runs no model: the tests use a stand-in `claude`.

In a clone of the repository, on one commit of `main` that holds task 01, make 20 runs of `just check` one after another. Before each one, read the 1-minute load average with `uptime`, the first of its three figures, and start the run only when it is 90 or more. Load the machine on purpose, for example with enough `yes > /dev/null` processes to hold it there, and stop them afterwards, or run while it is busy with other work. This slows everything else on the machine, including other sessions' test runs.

Write the record in `docs/eval-start-under-load.md` (new). It gives the date, the machine, the commit, how the load was made, and one line for each run: its number, the load read just before it, its exit status and each test that failed. Keep the full output of each failed run until its reason is in the record.

For each test that failed, run it on the same commit on the idle machine. When it fails there too, it does not count against R2, and the record says so. When it passes there, the record holds what the failure showed, and says the runs do not meet R2. A failure in a test that does not use `start_eval` shows only what that test's own assertions show, so its reason may take more work to get.

Design no fix before a failure shows its reason (C1 in the spec). When one does, the plan is revised on `plan/eval-start-tests-hold-under-load` with the fix and the files it changes. When no run has such a failure, the record says that this does not prove the suite is steady (C2).

## Done when

- `docs/eval-start-under-load.md` gives the date, the machine, the commit, which holds task 01, and how the load was made.
- It lists 20 runs in a row on that commit, each with its number, a 1-minute load average of 90 or more read before it, its exit status and each test that failed.
- For each test that failed, it says whether the test passes on that commit on the idle machine.
- For each test that passes there, it holds what the failure showed and says the runs do not meet R2.
- When no run has such a failure, it says that this does not prove the suite is steady.
- No file under `tests/` or `src/` changes, and `just check` exits 0.
