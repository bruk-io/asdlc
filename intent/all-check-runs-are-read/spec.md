---
kind: spec
---
# Spec: Check runs past the first 100 are dropped, so first-pass CI can read as passed

## Requirements

### R1: `first-pass-ci` is worked out from every check run GitHub lists for the commit it judges, however many pages it gives them in

A build whose judged commit has 120 check runs, all passed but one that comes after the first 100 and failed, counts as not passed.

### R2: `first-pass-ci` has no number when GitHub gives fewer check runs for a judged commit than it says there are

`asdlc measure list` and `asdlc measure show first-pass-ci` both say why there is none, as they do today when a commit's check runs cannot be read.

## Design

`_check_runs` in `src/asdlc/io/github.py` makes one request with `per_page=100` and reads `check_runs` from the one object it gets back. It changes in two ways:

- It asks with `--paginate`, as the other lists in that file do. GitHub answers this route with an object for each page, not an array, so `_pages` cannot read it as it is. The output is one object after another, and each one's `check_runs` are joined. A page that is not such an object makes the whole answer None.
- It counts the runs it was given, each `id` once, and gives None when that is fewer than the `total_count` of any page. Counting each once means that a run listed on two pages, as can happen when one is added between two requests, does not stand in for one that was missed.

The count is made in `io` because it asks whether the list was read whole, which is the same question as whether it could be read. What `check_runs` hands back keeps its shape, so `src/asdlc/cli.py` and `src/asdlc/domain/measures.py` do not change. `_first_ci` already gives no number, with the reason "GitHub did not answer", when any judged commit's runs are None. That covers R2, and a later page that cannot be read.

Tests: `tests/io/test_github.py` stands in for `gh` with a file for each route. Its check-run answer gains `total_count` and an `id`, and it gains cases for an answer of more than one page and for one that holds fewer runs than it says. A test of the app layer, in `tests/test_cli.py`, holds R1 and R2 as `measure` prints them.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|

## Open questions from intent

## Areas of concern

### C1: GitHub itself leaves check runs out past 1,000 check suites, and the design may not see it
- owner: asdlc-loop

GitHub's documentation for listing a commit's check runs says that when there are more than 1,000 check suites, it limits the runs to those of the 1,000 most recent. It does not say whether `total_count` counts the ones left out. If it does not, R2's comparison matches and a number is printed from part of the runs, which is not what the intent's outcome or R1 allows. This was not tried against GitHub.

Meeting it for certain means listing the commit's check suites and then the runs of each, which is many more requests for every judged commit. The proposal is to accept the limit and not build that.

Decided 2026-12-25 by an agent in the owner's place: accept the limit and do not build that. R1 asks for every run GitHub lists, so it promises nothing about runs GitHub leaves out. This falls short of the intent's outcome only for a commit with more than 1,000 check suites. Not taken: listing each check suite and then its runs, at many more requests for every judged commit.
