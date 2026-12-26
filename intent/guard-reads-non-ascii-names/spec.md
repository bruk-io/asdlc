---
kind: spec
---
# Spec: The guard in task stop misses a document whose name is not ASCII

## Requirements

### R1: `asdlc task stop` judges a changed document under `intent/` whose name is not ASCII as it judges one with an ASCII name

A task branch that changes `intent/claims/noté.md` along with code is refused, as one that changes `intent/claims/note.md` is.

### R2: `asdlc branch check` judges a changed document under `intent/` whose name is not ASCII as it judges one with an ASCII name

### R3: The push hook judges a changed document under `intent/` whose name is not ASCII as it judges one with an ASCII name

### R4: The guard reads a document on `main` whose name is not ASCII as being on `main`

An archive branch that retires such a document is marked, as it is for an ASCII name, and is not refused because the document "is not on main".

### R5: `asdlc task stop`, `asdlc branch check` and the push hook judge a changed document whose name is not valid UTF-8, and none of them fails on reading its name

For `asdlc task stop` this holds for every name it reads on the way to the guard and after it: from the branch's commits, from `main` and from the checkout.

### R6: A change to a file with an ASCII name that the guard allows today is still allowed

## Design

Today `changed_since` and `documents_on` in `src/asdlc/io/git.py` read git's output as lines and as words. Under git's default `core.quotePath`, a name with a byte outside ASCII is printed in double quotes with escapes, so it no longer starts with `intent/`, and `rule` in `src/asdlc/domain/guard.py` does not take it for a document. `asdlc task stop`, `asdlc branch check` and the push hook all get their changed files from `changed_since`.

- Both functions ask git for NUL-separated names (`-z`), as `uncommitted`, `paths_held` and `changes_between` in the same file already do. Git then neither quotes nor escapes a name, whatever `core.quotePath` is set to. Setting `core.quotePath=false` alone is not enough: git still quotes a name that holds a double quote, so `noté"x.md` would still be missed.
- Both read git's output as bytes and decode each name as UTF-8, replacing what does not decode, as `paths_held` does. A name that is not UTF-8 keeps its `intent/` prefix, so it is judged. It is not left out, as `changes_between` leaves it out, because a name left out is a name the guard allows. Two such names in one folder can decode to the same text; the guard then judges them as one name.
- `asdlc task stop` reads names in more places than these two, and each must get through a name that is not UTF-8. `read_start` calls `commits` on the task branch before the guard is asked, and `_faults` calls it again. `commits` sets `core.quotePath=false` and decodes strictly, so such a name raises `UnicodeDecodeError` before anything is judged. `commits` asks for names with `-z` and gives them in the same form as `changed_since`, so that the rules of `faults` judge a non-ASCII name as they judge an ASCII one. Its records are told apart in a way that a control character in a name cannot split.
- `document_texts_at` (the names `ls-tree` lists at `main`), `uncommitted` (`status`), `conflicts` (`diff`) and `merge` (what git prints when it merges, which can name a file) also decode strictly today. Each reads git's output as bytes and decodes it with replacement. `document_texts_at` reads each text by its object id, so a name that was replaced still gets its text. The text of a document is decoded as before.
- Other commands that call these functions gain the same, but R5 asks it only of the three it names.
- Reading with `-z` also stops `documents_on` splitting a name at a space.
- R6 bears on ASCII names that hold a double quote, a backslash or a control character. Git quotes those today, so the guard does not take them for documents and allows changes to them that it refuses for other names. With `-z` they would arrive unquoted and be refused. To keep R6, `changed_since` and `commits` go on giving such a name in a form that does not start with `intent/`: a name that is all ASCII and holds one of those characters is given in double quotes. See C1.

`src/asdlc/domain/guard.py` does not change.

Tests of each reader go in `tests/io/test_git.py`, on a real repository because git's own naming is what they check. A name that is not UTF-8 is put in the index with git plumbing, since not every file system can hold one.

R5 is also proved through `asdlc task stop` itself, in `tests/test_task_stop.py`: a task branch whose commit changes such a document along with code is refused by the guard, and the command does not fail on the name. The entry is marked skip-worktree, so that `git status` does not report a file that was never written and the run reaches the guard.

The intent `guard-refuses-when-diff-fails` also bears on `changed_since`. Neither needs the other first, and whichever is built second is built on the first.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Changes the guard allows today to files with ASCII names are still allowed. | R6, and the design's handling of ASCII names that git quotes today |

## Open questions from intent

## Areas of concern

### C1: The guard goes on missing a document whose ASCII name git quotes
- owner: asdlc-loop

A document under `intent/` whose name holds a double quote, a backslash or a control character is missed today for the same reason as a non-ASCII one. The intent asks only about names that are not ASCII, and its constraint says changes the guard allows today to files with ASCII names are still allowed, so this spec leaves them as they are. Judging them too would contradict that constraint.

**Decided 2026-12-25 by an agent in the owner's place:** keep the spec as written, and leave these names for an intent of their own.

Reason: the intent's constraint keeps what is allowed today for ASCII names, and no name asdlc makes holds these characters.

Not taken: revising the constraint, dropping the quoted form and wording R6 to except these names.
