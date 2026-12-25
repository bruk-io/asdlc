---
kind: plan
---
# Plan: An interrupted eval run can be left running and its spend is not recorded

## Files that change

- src/asdlc/io/evals.py
- src/asdlc/domain/evals.py
- src/asdlc/cli.py
- tests/io/test_eval_runs.py
- tests/domain/test_eval_cases.py
- tests/test_eval_start.py
- docs/eval-isolation.md
- README.md

## Order of work

### Step 1: Find out whether `claude` puts its tools' commands in process groups of their own

The spec's C4 asks for this to be tried before the rest. It decides what step 6 says in `README.md`.

Run the command `docs/eval-isolation.md` records, in an empty folder made directly under `/tmp`, from a session of its own (`start_new_session=True`), with a prompt that has the Bash tool run a long `sleep`. While it runs, read the process group of `claude` and of the `sleep` with `ps -o pid,ppid,pgid,command`. Then kill `claude`'s group with SIGKILL and look for the `sleep` again. This runs a model and spends money, so it takes someone who is allowed to do that. Keep the limit small with `--max-budget-usd`.

Add to `docs/eval-isolation.md` the date, the Claude Code version, the two group ids and whether the `sleep` outlived the kill. If it did, capture an intent for what is left running, as C4 decides.

### Step 2: Let a program be interrupted without being left running

All in `src/asdlc/io/evals.py`.

- Add a context manager for the signals. Inside it the first SIGINT, SIGTERM or SIGHUP raises `KeyboardInterrupt`, and later ones are ignored. A signal that was ignored on entry stays ignored. It notes that it took a signal, in something `cli.py` can read after the block has ended, and puts the old handlers back on exit.
- Add a second context manager that holds a signal for the length of its block and acts on it at the end. Outside the first one it does nothing.
- `run` starts the program under the hold, so the signal is not acted on until the program is inside the `try` whose `finally` calls `_end`. It takes a new argument, a function it calls once the program is up and inside that `try`. It is not called when the program could not be started.
- When `run` is interrupted it calls `_end`, then reads what is left in the output file and gives each line not yet handed over to `refused`, then raises again. What `refused` returns then is ignored.
- `_git` and `file_bytes` start git as `run` starts a program: in a session of its own, held until it is inside a `try`, with `_end` in the `finally`. `_git` still passes `stdin` and returns text, and `file_bytes` still returns bytes.

`intent/eval-ignores-inherited-git-dir/spec.md` also changes `_git` and `file_bytes`, to give git an environment. Keep whatever environment they pass by the time this is built.

In `tests/io/test_eval_runs.py`, send the test's own process each of the three signals while a program that has started a child is running, and check that neither is left. Do the same with a stand-in `git` first on `PATH`. Set the handlers each test starts from, since a runner can start pytest with a signal ignored. Add tests for an ignored signal, a second signal, a held signal and the lines handed over on an interrupt.

### Step 3: Run `eval start` inside it and exit 130
- delivers: R1, R2

In `src/asdlc/cli.py`, the body of `eval_start` runs inside the context manager of step 2. The interrupt is not caught for good anywhere, so no further run starts.

`main` exits `INTERRUPTED` when the context manager took a signal, however `cli.main` ended: by `Abort`, `KeyboardInterrupt`, `OSError` or `SystemExit`. click writes to stderr before it raises `Abort`, and exits 1 by itself on a broken pipe, so catching `Abort` alone is not enough. Before exiting, flush stdout and stderr, and point each one that cannot be flushed at `/dev/null`.

The tests go in `tests/test_eval_start.py` and run the command as a process of its own, since `CliRunner` does not go through `main`. With the stand-in `claude` sleeping, and `--runs 2`, send each signal and check the exit status, that nothing the stand-in started is still running, and that the stand-in started once. Add one case where stderr is a pipe whose reader has gone.

### Step 4: Record a run that was interrupted
- delivers: R3, R4, R7

In `src/asdlc/domain/evals.py`, add a function that takes the case's name, the cost if one is known, the run's limit and the model the output named, and gives an `Outcome` that is `failed`, with `interrupted` as the reason. The cost is the one known, and otherwise the limit, as C1 and C2 decide. Test it in `tests/domain/test_eval_cases.py`.

In `src/asdlc/cli.py`:

- Split what `eval_start` does in `told` in two: appending the run's line to the record, and printing it. The append runs under the hold of step 2, together with noting that the line is written.
- `_replay` is given the append, and calls it with the outcome it judged, or refused, before it removes any copy. `eval_start` still prints, and still records the `not run` outcomes itself.
- `_replay` keeps the lines `claude` prints through the function it passes to `run` for each line, which still returns `evals.isolation_problem(line)`. It notes that the program is up through the new argument of `run`.
- When `_replay` is interrupted after the program is up and before the line is written, it appends the interrupted outcome, built from `evals.ended(lines)`, and raises again. This covers the run itself and the judging after it. Before the program is up, nothing is appended.

In `tests/test_eval_start.py`, interrupt a run before the stand-in prints its result and after it, during the checks of the run's copy, and during the checks of the untouched copy. Check the number of lines in the record, and the verdict, reason and cost of each. The tests already there show that a run that ends by itself is recorded as before.

### Step 5: Clean up the copies of an interrupted run
- delivers: R5, R6

In `_replay` in `src/asdlc/cli.py`, make the three folders one at a time inside the `try`, each under the hold of step 2 together with adding it to what the `finally` removes. The `finally` removes them under the hold, so a first signal that arrives during the removal does not stop it. With `--keep`, the line that says where the copies are ignores an `OSError`, and an interrupted run's output is written to `{ran}.jsonl` as a finished one's is, ignoring an `OSError` there too.

In `tests/test_eval_start.py`, have the stand-in record the folder it runs in, interrupt it, and check that no new `/tmp/asdlc-eval-*` folder from this run is left without `--keep`, and that they are there with it. Tests run in parallel, so look only for the folders this command made, not for every `asdlc-eval-*` folder.

### Step 6: Say what an interrupted run leaves

In the eval paragraphs of `README.md`, say that an interrupted run is recorded as `failed` with the reason `interrupted`, at the cost `claude` printed or else the run's limit, and counts as not passed. Say that SIGKILL and a loss of power are not covered, and that a program that leaves its process group survives. If step 1 found that `claude` puts its tools' commands in groups of their own, say that those are left running.

## Risks

- Step 2 is the riskiest. A signal can arrive between any two lines, and a gap between starting a program and the `try`, or between writing the line and noting it, leaves a program running, a run unrecorded or a line written twice. A test that sends a signal at an arbitrary moment can pass by luck, so put the signal where the test controls it.
- Step 1 spends money. An agent that may not run `claude` cannot do it, and then a person does.
- C4: R1 does not reach a program that leaves its process group. Step 1 finds out whether this includes what the agent is running.
- C1: a run with no printed cost is recorded at its limit, which can be more than was spent.
- C2: stopping a run by hand lowers `eval-pass-rate`.
- C3: SIGKILL and a loss of power still leave the run alive and unrecorded.
- C5: a crash while a run is judged still drops its record. It is not part of this plan.
- `_git` is under every step that makes a copy, so a mistake there breaks every run and not only an interrupted one.

## Proof

- R1: the tests of step 2 in `tests/io/test_eval_runs.py`, for a program, its child and git, and the three signal tests of step 3 in `tests/test_eval_start.py`.
- R2: the tests of step 3 in `tests/test_eval_start.py`: exit status 130, the stand-in started once with `--runs 2`, and 130 with stderr's reader gone.
- R3: the tests of step 4 in `tests/test_eval_start.py`: one line in the record for a run interrupted while running or being judged, and none for one interrupted before its program started.
- R4: the test of step 4 where the stand-in prints its result and then sleeps: the line holds that cost and not the limit.
- R5: the test of step 5 without `--keep`: none of the command's folders is left under `/tmp`.
- R6: the test of step 5 with `--keep`: the folders are where the warning says.
- R7: the tests already in `tests/test_eval_start.py` pass unchanged, and `just check` exits 0.
