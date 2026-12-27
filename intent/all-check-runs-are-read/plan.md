---
kind: plan
---
# Plan: Check runs past the first 100 are dropped, so first-pass CI can read as passed

## Files that change

- src/asdlc/io/github.py
- tests/io/test_github.py
- tests/test_cli.py

## Order of work

### Step 1: Read every page of a commit's check runs, and give none when the list is short
- delivers: R1, R2

In `src/asdlc/io/github.py`:

- `_check_runs` asks with `--paginate`, keeping `filter=all` and `per_page=100`, as `closed_pulls` and `_timeline` ask for their lists.
- GitHub answers this route with one object for each page, printed one after another. `_pages` takes only arrays, so move its loop over `raw_decode` into a helper that gives each JSON value in the text, or None when anything else is there. `_pages` uses the helper and keeps what it returns.
- `_check_runs` uses the same helper and joins the `check_runs` of every page. It gives None when the program fails, when there is no page, or when a page is not an object with a list `check_runs` and an integer `total_count`.
- It keeps one run for each integer `id` (`_field` reads only text, so read the `id` itself), and gives None for a run with no such `id`. It gives None when the number kept is smaller than the `total_count` of any page.
- What it hands back keeps its shape, `(name, conclusion, started)` for each run, so `check_runs`, `src/asdlc/cli.py` and `src/asdlc/domain/measures.py` do not change. `_first_ci` in `measures.py` already gives no number, with "GitHub did not answer", when a judged commit's runs are None.

In `tests/io/test_github.py`, the `CHECKS` answer gains `total_count` and each run an `id`. Add cases, through `github.check_runs` and the `answers` fixture:

- two objects back to back give the runs of both;
- a run listed on both pages is given once, and does not make up for one that is missing;
- fewer runs than `total_count` says give None;
- a later page that is not such an object gives None.

In `tests/test_cli.py`, add a test that runs `measure list` and `measure show first-pass-ci` on the `remote` fixture (`_closed` in `cli.py` asks GitHub only when the repository has a remote), with `asdlc.gh` set to a script of the test's own, as `test_eval_new_writes_a_case_from_a_merged_pull_request` sets one. The script answers the routes the `answers` fixture answers: one closed pull request on a `task/` branch that is not a draft, a timeline with a `committed` event dated before the pull request was opened, and the check runs. For the check runs it prints the first page, and prints a later page only when `--paginate` is among its arguments, as `gh` does, so asking without the flag gets the first 100 runs alone. The `answers` fixture prints the same whatever flags it gets, so the cases in `tests/io/test_github.py` do not show that the flag is passed. One case answers 120 runs over two pages, each with its own name and `id`, all `success` but one `failure` after the first 100. Another says 120 and gives 100. The test runs `show` with `-v`, because `measure_show` writes the reason for a missing value through `_note`, which prints only then, to stderr.

## Risks

- A shape of answer that was not foreseen leaves `first-pass-ci` with no number where it had one. The tests stand in for `gh`, so they do not show what GitHub and `gh --paginate` really send. Running `asdlc measure show first-pass-ci` in this repository after the change shows that a real one-page answer is still read. It does not try a commit with more than 100 runs.
- A commit with more than 100 check runs costs one request for each further page. This runs once for every judged commit.
- C1 in the spec: past 1,000 check suites GitHub leaves runs out, and `total_count` may not count them. The spec records the decision to accept that limit, so nothing here lists check suites.

## Proof

- R1: the test in `tests/test_cli.py` with 120 runs and a failure after the first 100, in which `measure show first-pass-ci` gives the build 0% and `measure list` shows 0% for `first-pass-ci`. Its stand-in gives the second page only with `--paginate`, so the test fails when the flag is left out. The case of two pages in `tests/io/test_github.py`.
- R2: the test in `tests/test_cli.py` that says 120 and gives 100, in which `measure list` and `measure show first-pass-ci -v` both give "GitHub did not answer" and no number. The cases of a short list and of a run listed twice in `tests/io/test_github.py`.
- `just check` exits 0.
