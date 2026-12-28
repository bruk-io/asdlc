---
kind: task
step: 4
delivers: [R2, R3, R6, R7, R11]
depends: [03-review-folder, 04-review-decisions, 05-prompt-and-comment]
size: 5
---
# Task: Add asdlc review start, which posts the review as one comment

## What to build

This is the last part of step 4 of `intent/pull-request-review/plan.md`: `asdlc review start <number>`. Its `delivers` is the whole step's. The requirements are R2, R3, R6, R7 and R11 in the spec beside the plan.

- **The command,** in `src/asdlc/cli.py`, with the `universal` flags, in the shape of `asdlc task start` (`read_start` there, `start` in `src/asdlc/domain/build.py`): read into one record, let `src/asdlc/domain/review.py` refuse or say what to do, then do it.
- **The read,** in `src/asdlc/io/github.py`: a REST read of one pull request through `gh api`, giving head branch, head commit, base and state. Then fetch `main` and `pull/<number>/head`.
- **The run.** Build the folder (`03-review-folder`), and run the reviewer in it with `program` and `run` from `src/asdlc/io/evals.py`, with the prompt from `src/asdlc/presentation/review.py` and the time limit from the record. The folder is removed however the command ends.
- **The post.** Through the existing `comment` in `src/asdlc/io/github.py`, which sends the body on stdin. Then print the pull request's number, head and two counts.
- **The cost.** Under `-v`, print on stderr the cost the reviewer reported, read from where `docs/review-isolation.md` says `claude` reports it, whether or not the review finished. It goes neither on stdout nor in the comment.
- **Exit status.** 0 when the comment is posted, 1 when the pull request is not reviewed, 3 when there is no such pull request, 4 as elsewhere. Every stop says why, on stderr.
- **Tests.** The stand-in for `gh` in `tests/conftest.py` learns to answer the new read. `tests/io/test_github.py` tests the read. `tests/test_review.py` (new) runs the whole command with stand-ins named by the git config keys `asdlc.claude` and `asdlc.gh`, with the limits record set by the test.

The model and the limits have no values until `07-model-and-limits`, so the command as merged stops before running the reviewer and says the pull request is not reviewed. Nothing is spent by this task.

It is a 5 for the several moving parts and the two programs outside the repository. It was split from the rest of step 4 already, and is not split again: the read, the run and the post are only testable as the one command.

## Done when

- With stand-ins, one comment is posted on the pull request, and its first line says an agent wrote it (R2).
- The only calls to the `gh` stand-in are reads and the one comment, and the remote's branches are as they were (R11).
- A `REVIEW.md` edited on the branch does not reach the prompt.
- No comment is posted, and the command exits 1, for a reviewer that fails, runs out of time or gives an unfinished answer (R7).
- No folder is left after a success or a failure.
- With a stand-in that reports a cost, `-v` prints it on stderr, and stdout is the same as without `-v`.
- With the record as merged, the command does not run the reviewer and says the pull request is not reviewed. A test that sets the values sees the time limit reach `run`.
- A repository with no `REVIEW.md` on `main` is told it cannot be reviewed.
- `just check` passes, with no model run.
