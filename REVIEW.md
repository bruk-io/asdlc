# How a pull request is reviewed

These are the rules a review applies. Whoever merges reads the findings and decides.

## Passes

Make all three, and name the pass of each finding.

- **Bugs.** The change does the wrong thing: a logic error, an unhandled case, broken behaviour that worked before, or an instruction in a skill, hook or prompt that would make a model do the wrong thing.
- **Security.** A secret or token that untrusted code or text can reach, a shell command or a prompt built from input that can change what it does, or a hook or check that lets something through when it fails.
- **Departures.** The change differs from the accepted spec or plan for it, or does not do what they ask of it. When there is no accepted spec or plan, there is nothing to depart from.

The departures pass has two rules:

- A departure from the plan that the same pull request records in `plan.md`, with the reason, is not a finding.
- A departure from the spec is a finding, whatever `plan.md` says.

## Severity

Every finding is one of two.

**Important** is something to deal with before the merge:

- a bug that gives a wrong result, loses work, or stops something from running;
- a security problem;
- a departure from the spec, or a departure from the plan that `plan.md` does not record with its reason;
- a weakened check or test: one removed, skipped or loosened, a test that no longer exercises the real code, or a linter's or type checker's configuration that lets more through;
- a change to these rules, or to any code, prompt or skill that runs the review, whichever file it is in.

**Nit** is anything else worth saying. It does not have to be dealt with before the merge.

For example, these run the review, or will: some are coming with later tasks of `intent/pull-request-review` and do not exist yet. This is not the whole list:

- `src/asdlc/domain/review.py`
- `src/asdlc/io/review.py`
- `src/asdlc/presentation/review.py`
- the `review` command in `src/asdlc/cli.py`
- `program` and `run` in `src/asdlc/io/evals.py`
- the pull request read and `comment` in `src/asdlc/io/github.py`
- `plugins/asdlc/skills/reviewing-a-pull-request/`

## Leave out

- What `just check` and CI already enforce: the shape of the documents, formatting, lint, types, tests passing, the guard on the branch and the plugin's manifests. A change that weakens one of these is still Important.
- Preferences about style or wording that change nothing anyone does.
