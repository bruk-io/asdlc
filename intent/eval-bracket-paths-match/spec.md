---
kind: spec
---
# Spec: A may_change path with square brackets does not match its own file

## Requirements

### R1: A run that changed a file whose path a `may_change` entry spells exactly is not failed for that file

This includes a path with square brackets, such as `app/[id]/page.tsx`.

### R2: A case drafted from a merged pull request allows every file that pull request changed, whatever characters its path holds

This includes square brackets, double quotes, backslashes and tabs. A path that is not UTF-8 is left out, since a case file cannot hold it.

### R3: Every file that a `may_change` entry allows today is still allowed by it

This holds for a path pattern, such as `docs/*.md` or `app/[id]/page.tsx`, and for a folder entry ending in `/`.

### R4: A run that changed a file no entry of `may_change` covers fails

An entry covers a file when it spells the file's path, matches it as a pattern, or is a folder above it that ends in `/`.

## Design

Two places lose a path today.

- Judging a run: `outside` in `src/asdlc/domain/evals.py` reads every entry with `fnmatchcase`, which reads `[id]` as one character out of `i` and `d`. An entry will also cover a path that is equal to it, checked beside the pattern and the folder prefix. This meets R1 and, because it only adds a way to match, R3 and R4. Of `*`, `?` and `[`, only a bracketed set can keep a pattern from matching its own text.
- Drafting a case: `drafted` in the same file writes the changed paths into `may_change` as it is given them, and needs no change for brackets. `changes_between` in `src/asdlc/io/git.py` gives it those paths from `git diff --name-status`, split by line. Git quotes and escapes a path that holds a double quote, a backslash or a control character, even with `core.quotePath=false`, so the entry written is not the file's path. `changes_between` will ask for NUL-separated output (`-z`) and read it without translating line endings. This meets R2.

The case file keeps each path as it is, with only the escaping a TOML string already needs, so `written` and `read` do not change. See C2.

Tests: the matching is a unit test on plain data in `tests/domain/test_eval_cases.py`. The paths git gives are a test on a real repository in `tests/io/test_git.py`, because git's own quoting is what it checks.

No requirement in force is ended. `eval-case-starts-before-merge.R3`, that `may_change` names every file that differs, stays.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The path patterns in existing cases allow what they allow today, apart from a path that now matches itself. | R3: the equality check is added beside the pattern match, which is unchanged. |
| A file that no entry of `may_change` covers still fails the run. | R4 |

## Open questions from intent

### Q1: Is a hand-written entry with square brackets ever meant as a set of characters?
- answer: carried

Carried to C1, where it is decided: the set reading stays. The code reads such an entry as a set, but does not show whether anyone has meant it that way. None of the committed cases under `.asdlc/evals/` has a bracket in a `may_change` entry.

### Q2: Should a case file show the path as it is, or in an escaped form?
- answer: carried

Carried to C2, where it is decided: the path as it is.

## Areas of concern

### C1: A bracketed path in `may_change` also allows other files
- owner: asdlc-loop

The entry `app/[id]/page.tsx` will allow that file, and will go on allowing `app/i/page.tsx` and `app/d/page.tsx`. So a case drafted from a pull request can pass a run that changed a file the pull request did not. The intent's constraint keeps what existing patterns allow, so this spec does not take the set reading away. The proposal is to accept this. Ending the set reading, if nobody means it, would change that constraint and needs the intent revised.

**Decided 2026-12-25 by an agent in the owner's place:** accept it: a bracketed entry goes on being read as a set as well as matching its own path.

Reason: it keeps what existing patterns allow, as the intent's constraint asks, and the other files it allows are ones such an entry allows today. The cost is that a drafted case can pass a run that changed one of them.

Not taken: ending the set reading, which changes the constraint and needs the intent revised.

### C2: The form of a bracketed path in a case file is a choice for a person
- owner: asdlc-loop

The proposal is the path as it is: it can be read and typed by hand, and drafting needs no escaping. The other form, such as `app/[[]id]/page.tsx`, matches only the one file, so a drafted case would not allow the extra files in C1, but it is harder to read. If that form is chosen, `drafted` escapes each path and the design changes. R1 to R4 hold either way.

**Decided 2026-12-25 by an agent in the owner's place:** the case file shows the path as it is.

Reason: a person reads and edits these files, and drafting needs no escaping.

Not taken: writing `app/[[]id]/page.tsx`, which allows only the one file but is harder to read and to type.
