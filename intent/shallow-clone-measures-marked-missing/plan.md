---
kind: plan
---
# Plan: Commit-based measures print wrong numbers in a shallow clone with no warning

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/measures.py
- src/asdlc/cli.py
- README.md
- tests/io/test_git.py
- tests/domain/test_measures.py
- tests/test_cli.py

## Order of work

### Step 1: Give no value in a shallow clone for the six indicators that depend on the commit history
- delivers: R1, R2, R3, R4, R6, R7, R8

In `src/asdlc/io/git.py`, add `is_shallow(root: Path) -> bool`, true when `git rev-parse --is-shallow-repository` prints `true`.

In `src/asdlc/domain/measures.py`, add a public constant for the reason, such as `SHALLOW = "the clone is shallow"`, and give `measures` a `shallow: bool = False` argument. In its inner function `one`, when `shallow` is true and the indicator is `time-to-intent`, `intent-churn`, `intent-to-spec`, `spec-rework`, `diff-matches-plan` or `repeated-mistakes`, return `Measure(i, missing=SHALLOW)`. That check comes after the `why_none` one and before the `pulls is None` one, so `diff-matches-plan` gives the clone as its reason even when GitHub did not answer. `since` already returns a missing measure unchanged, and `text.measure_line` and `data.measure` in `src/asdlc/presentation/` already give a measure's note, so neither changes.

In `src/asdlc/cli.py`, `_measures` passes `git.is_shallow(root)` to `measures`. The fetch stays as it is, and nothing completes the history.

R8 depends on `intent/measures-count-merges-into-main`, whose work leaves a merged pull request out when `main` does not hold it. Look at `src/asdlc/domain/measures.py` on `main` when this step starts:

- If that work is not there, no merged pull request is left out this way, and R8 asks for no code here. Whoever builds that work second then does R8, as the spec's design says.
- If it is there, then when `shallow` is true and `main` as the clone holds it has neither the last commit nor the merge commit of a merged pull request that would be left out, give `Measure(i, missing=SHALLOW)` for every indicator that reads when a pull request was merged. From the code today those are the ones in `from_pulls`, directly or through `_ended` and `_of`. Add the case to `tests/domain/test_measures.py`.

In `README.md`, under "Measures and evals", say that these six have no value in a shallow clone.

Tests:

- `tests/domain/test_measures.py`, on plain data: with `shallow=True` each of the six is missing with the reason, has no basis and stays so through `since`; `diff-matches-plan` gives it with `pulls=None`; every other indicator equals its value with `shallow=False`.
- `tests/io/test_git.py`: `is_shallow` is false for the `repository` fixture and true for a `git clone --depth 1` of it through a `file://` URL.
- `tests/test_cli.py`: one test that makes such a clone, removes its `origin` so that no `gh` is asked, runs `measure list`, `measure list --since` and `measure show repeated-mistakes`, and reads the six rows.

### Step 2: Have `measure show` say on stderr that the clone is why
- delivers: R5

In `src/asdlc/cli.py`, `measure_show` prints a measure's reason only through `_note`, which needs `-v`. When `measure.missing` is the `SHALLOW` constant of step 1, print it with `click.echo(text.warning(...), err=True)` whether or not `-v` is given, naming the indicator. Every other reason stays behind `-v`, and stdout stays empty. Extend the command test of step 1 in `tests/test_cli.py` to run `measure show` without `-v` and read stderr.

## Risks

- Step 1 is the riskiest. A check placed after the `pulls is None` one would have `diff-matches-plan` blame GitHub, and one that is too wide would take values from indicators that do not depend on the history, against R6.
- R8 is shared with `measures-count-merges-into-main`, which has a spec on `main` and no accepted plan. C4 of that spec leaves shallow clones to this intent's R8: whichever of the two intents is built second does it, so the second build has to check for the first or R8 is missed.
- C1: showing the values as missing, and not completing the history, was decided by an agent in the owner's place. An owner who wants the history completed would change R1 to R5, and both steps with them.
- C2: `measuring-asdlc.R4` to `R6` stay in force and say these indicators have values. They are read as holding where the history is whole, also decided by an agent in the owner's place.
- A shallow clone loses these six values even when the missing history would not have changed them. The spec chooses that.

## Proof

- R1: the domain test of the six with `shallow=True`, in `tests/domain/test_measures.py`, and the command test in `tests/test_cli.py`, where each of the six rows shows `-` and 0. With `--json`, its `value` is `null`.
- R2: the same two tests read the note of each of the six.
- R3: the command test runs `measure list --since` with a date the clone's one commit is after, and the six still show the reason.
- R4: the command test: `measure show repeated-mistakes` prints nothing on stdout. The domain test: each of the six has no basis.
- R5: the command test: `measure show repeated-mistakes` without `-v` says on stderr that the clone is shallow.
- R6: the domain test that compares every other indicator with `shallow` true and false on the same data.
- R7: `is_shallow` is false for a full clone (`tests/io/test_git.py`), and the existing measure tests in `tests/domain/test_measures.py` and `tests/test_cli.py` pass unchanged.
- R8: if `measures-count-merges-into-main` is built by then, the domain case in step 1. If not, a person checks that no merged pull request is left out for what `main` holds, and R8 is proved when that work is built.
