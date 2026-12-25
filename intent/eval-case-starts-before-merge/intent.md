---
kind: intent
author: asdlc-loop
---
# Intent: A case drafted by eval new can be unpassable when main was merged into the pull request's branch

## Problem

`asdlc eval new <name> --pr <n>` sets a case's `from` to the commit the branch's first commit was made on, whatever was merged into the branch later. It takes the tests in `grading` from the merge commit. When main was merged into the pull request's branch, those tests can depend on work that is on main but not at `from`, so no run can pass them, the accepted answer included.

This was reproduced on `main` at 202700b for merge 15b5b25 (pull request #115), by calling `left_at`, `merge_changes` and `drafted` directly. `from` was 458aa56, and `grading` was `tests/conftest.py`, `tests/domain/test_guard.py` and `tests/io/test_git.py`. The pull request's own diff applied cleanly at 458aa56, and with the graded tests from the merge commit 3 tests failed and 73 passed. One failure was `AttributeError: module 'asdlc.io.git' has no attribute 'lacks'`. `asdlc eval new` itself was not run end to end.

`asdlc eval start` refuses only a case whose checks already pass, so it runs such a case and the money is spent.

The behaviour follows the wording of the design in `intent/measuring-asdlc/spec.md`: "the commit the pull request left `main` at".

## Proposed outcome

- A case drafted from a pull request whose branch had main merged into it can be passed by that pull request's own change.
- When such a case cannot be drafted, the person is told before any run is paid for.

## Affected users and systems

Anyone who drafts eval cases with `asdlc eval new` and runs them with `asdlc eval start`.

## Constraints

- A case drafted from a pull request whose branch never had main merged into it is drafted as now.
- A run's copy of the repository holds nothing later than `from`.

## Open questions

### Q1: Where should a case start when the branch's own diff does not apply to main without what was merged in, as with stacked pull requests?

### Q2: Should a case that cannot be passed be refused, or drafted with a warning that names the files?
