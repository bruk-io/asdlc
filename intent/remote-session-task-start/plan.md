---
kind: plan
---
# Plan: Start a task from a Claude Code remote session

## Files that change

- src/asdlc/io/github.py
- tests/conftest.py
- tests/io/test_github.py
- tests/test_cli.py
- tests/test_task_start.py
- tests/test_walk.py

## Order of work

### Step 1: The stand-in for `gh` answers the REST calls
- delivers: R7

In `tests/conftest.py`, `GH_STAND_IN` answers two `api` calls in place of `pr list` and `pr create`: `api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100`, which prints `pulls.json`, and `api -X POST repos/{owner}/{repo}/pulls` with `-f head=<branch>` and `-F draft=true`, which adds a row and prints it as REST does. It takes `-X`, `--paginate`, and any `-f` or `-F` field, reading only `head` and `draft` from them. Any other flag, `--slurp` included, and any other route is refused, so a test sees a call whose flags or route changed; a changed field is seen by the tests that check the call word for word, not by the stand-in. It keeps answering `pr ready` and `pr comment`. `pulls.json` holds rows in REST's shape, `{"head": {"ref": ...}, "draft": ..., "number": ..., "html_url": ...}`, and `pull_row` gives that shape, so `write_pulls` and `held_pulls` follow. The file `fail` still names `list`, `create`, `comment` or `ready`. No eval scaffold copies the stand-in, so none changes. The stand-in's own tests in `tests/io/test_github.py` move to the new calls, and `pr ready` stays as it is, which is R7.

### Step 2: The tests ask for the REST calls, and fail
- delivers: R1, R2, R3, R4, R5, R6

In `tests/io/test_github.py`: the program is asked for `api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100`; rows are read from REST's names; pages printed back to back are all read, 101 rows across two arrays (R3); anything after a page that is not an array is None, and so are the shapes that were None before (R4); the program `asdlc.gh` names is run, and `gh` once it is unset (R5); a draft is opened with `api -X POST` and its link read from `html_url`, and a response that is empty, not JSON, or has no link is a failure that says "no link" (R6). In `tests/test_cli.py` `ASKED` is the new call, in `tests/test_task_start.py` `opened` finds the `POST` and reads its `-f` fields, and in `tests/test_walk.py` the fake `gh` prints a REST row. Run `uv run pytest -q -n auto` and see these fail before Step 3.

### Step 3: `open_pulls` and `open_draft` go through `gh api`
- delivers: R1, R2, R3, R4, R5, R6, R8

In `src/asdlc/io/github.py`: `open_pulls` runs `<program> api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100`, and `_pages` reads one JSON array or several back to back with `json.JSONDecoder.raw_decode`, None for anything else. `_pull` reads `head.ref`, `number`, `html_url` and `draft`. `open_draft` runs `<program> api -X POST repos/{owner}/{repo}/pulls -f title=... -f head=<branch> -f base=main -f body=... -F draft=true` and `_link` reads `html_url` from what it prints. `set_ready` is not changed, and its docstring says GitHub's REST API has no route for it. The module docstring says why listing and opening use REST. `cli.py`, `domain` and `presentation` do not change.

## Risks

- A gh that prints pages differently from what `_pages` reads would read as no answer: every task would read as not in review, and `task start` would refuse. gh 2.89.0's output was checked by hand on this repository; the back-to-back form is covered by a test.
- `{owner}` and `{repo}` are filled by gh from the checkout's remotes, as `gh pr list` found the repository. A checkout whose remotes gh reads differently would list another repository's pull requests; that is no different from today.
- Step 1 is the riskiest: the stand-in is shell, and a stand-in that answers a call the real gh would refuse lets a wrong call pass. It refuses every flag and route it was not built for, though it accepts any `-f` or `-F` field, and Step 3's proof is run against the real gh as well.
- C1 in the spec: a draft cannot be marked ready from a remote session, so a draft opened there is marked ready on github.com. This change does not touch that.
- C2 in the spec: an installed plugin does not get this until `plugin.json`'s version changes. This change leaves the version alone, as earlier changes did.
- Follow-up: `open_draft` keeps only stderr when the program fails, and `gh api` prints GitHub's error detail on stdout, so a refused draft may explain less than `pr create` did.

## Proof

- R1: `tests/test_cli.py::test_each_place_a_state_is_shown_reads_the_open_pull_requests` and `tests/io/test_github.py::test_each_open_pull_request_is_a_branch_a_number_a_link_and_draft_or_not`; and in a Claude Code remote session with `asdlc.gh` unset, `uv run asdlc task list -v` on this repository shows `building-a-task/05-task-start-resume` as `in review` with no "listed no pull requests" line, where `main` before this change printed "gh listed no pull requests".
- R2: `tests/test_task_start.py::test_a_start_moves_the_checkout_to_a_branch_from_the_remotes_main_and_opens_a_draft` and `tests/io/test_github.py::test_a_draft_is_opened_against_main_and_its_link_is_what_comes_back`; and this change's own draft pull request is opened, in a remote session with `asdlc.gh` unset, by calling `github.open_draft` from the working tree.
- R3: `tests/io/test_github.py::test_pages_printed_one_after_another_are_all_read` and `test_gh_is_asked_for_the_open_pull_requests_with_their_draft_and_link`, which checks `--paginate`.
- R4: `tests/io/test_github.py::test_gh_failing_or_missing_is_no_answer_not_an_empty_one`, `test_an_answer_that_is_not_the_list_asked_for_is_no_answer` and `test_pages_with_anything_but_an_array_after_them_are_no_answer`.
- R5: `tests/io/test_github.py::test_the_program_the_key_names_is_run_in_place_of_gh` and `test_a_program_the_key_names_that_is_missing_or_cannot_run_is_no_answer`.
- R6: `tests/io/test_github.py::test_a_draft_is_opened_against_main_and_its_link_is_what_comes_back`, `test_a_draft_that_cannot_be_opened_gives_what_the_program_said` and `test_a_program_that_opens_a_draft_and_prints_no_link_did_not_open_one`.
- R7: `tests/io/test_github.py::test_a_pull_request_is_marked_ready_and_made_a_draft_again`, unchanged, still sees `pr ready 3` and `pr ready 3 --undo`.
- R8: `tests/io/test_github.py::test_gh_is_asked_for_the_open_pull_requests_with_their_draft_and_link` and `test_a_draft_is_opened_against_main_and_its_link_is_what_comes_back` check each call word for word, so no `--slurp` and nothing past what gh 1.10.0 has; gh's own source has `{owner}` and `{repo}` filled in `api` routes from v1.10.0 (commit 59b4d5cb7), and only `:owner` and `:repo` before it. On a machine where `gh pr list` works, `uv run asdlc task list -v` shows the same pull requests in review as `gh pr list` does, checked by hand.
- All of it: `just check` passes, and CI on the pull request.
