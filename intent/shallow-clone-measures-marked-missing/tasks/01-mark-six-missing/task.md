---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R6, R7, R8]
size: 3
---
# Task: Give no value in a shallow clone for the six commit-based indicators

## What to build

Step 1 of the plan. A shallow clone holds a cut-off history, so six indicators print wrong numbers there: `time-to-intent`, `intent-churn`, `intent-to-spec`, `spec-rework`, `diff-matches-plan` and `repeated-mistakes`. Give each of them no value in a shallow clone, with a note that says why. The history is shown as missing and is not completed: the fetch stays as it is.

- `src/asdlc/io/git.py`: add `is_shallow(root: Path) -> bool`, true when `git rev-parse --is-shallow-repository` prints `true`.
- `src/asdlc/domain/measures.py`: add a public constant for the reason, such as `SHALLOW = "the clone is shallow"`, and give `measures` a `shallow: bool = False` argument. In its inner function `one`, when `shallow` is true and the indicator is one of the six, return `Measure(i, missing=SHALLOW)`. The check comes after the `why_none` one and before the `pulls is None` one, so `diff-matches-plan` gives the clone as its reason even when GitHub did not answer.
- `src/asdlc/cli.py`: `_measures` passes `git.is_shallow(root)` to `measures`.
- `README.md`, under "Measures and evals": say that these six have no value in a shallow clone.

`since` already returns a missing measure unchanged, and `text.measure_line` and `data.measure` in `src/asdlc/presentation/` already give a measure's note, so neither changes.

R8 depends on the intent `measures-count-merges-into-main`, whose work leaves a merged pull request out when `main` does not hold it. Look at `src/asdlc/domain/measures.py` on `main` when you start:

- If that work is not there, no merged pull request is left out this way and R8 needs no code here. Whoever builds that work second then does R8, as the spec's design says.
- If it is there, then when `shallow` is true and `main` as the clone holds it has neither the last commit nor the merge commit of a merged pull request that would be left out, give `Measure(i, missing=SHALLOW)` for every indicator that reads when a pull request was merged. When the plan was written those were the ones in `from_pulls`, directly or through `_ended` and `_of`. Add the case to `tests/domain/test_measures.py`.

The warning that `measure show` prints on stderr is the next task.

Tests:

- `tests/domain/test_measures.py`, on plain data: with `shallow=True` each of the six is missing with the reason, has no basis and stays so through `since`; `diff-matches-plan` gives it with `pulls=None`; every other indicator equals its value with `shallow=False`.
- `tests/io/test_git.py`: `is_shallow` is false for the `repository` fixture and true for a `git clone --depth 1` of it through a `file://` URL.
- `tests/test_cli.py`: one test that makes such a clone, removes its `origin` so that no `gh` is asked, runs `measure list`, `measure list --since` with a date the clone's one commit is after, and `measure show repeated-mistakes`, and reads the six rows.

## Done when

- In a shallow clone, `asdlc measure list` shows `-` and a count of 0 for each of the six, and with `--json` a `value` of `null`.
- The note of each of the six says that the clone is shallow, also with `--since`.
- `diff-matches-plan` gives that reason when GitHub did not answer.
- In a shallow clone, `asdlc measure show repeated-mistakes` prints nothing on stdout.
- Every other indicator has the same value and note with `shallow` true as with it false, except as R8 says.
- The measure tests that were there before pass unchanged.
- `README.md` says that the six have no value in a shallow clone.
- If the work of `measures-count-merges-into-main` is on `main`, R8's case is built and has a domain test. If it is not, the pull request says so.
- `just check` passes.
