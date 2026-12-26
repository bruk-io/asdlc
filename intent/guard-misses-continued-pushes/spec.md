---
kind: spec
---
# Spec: A push continued onto a second line is not judged

## Requirements

In these requirements a continued line is one that ends in a backslash and a line break that the shell which runs the line drops. The one-line form of a line is the same line with each such backslash and line break taken out.

### R1: A push written over continued lines is judged as the same push written on one line
- replaces: push-behind-shell-syntax-seen.R3

Whether it is judged at all, the checkout it is judged in, what it is taken to send and the verdict are those of the one-line form. This holds wherever the line is continued: between words, inside a word such as `git` or `push`, and after the last word. It holds too for a push in a here-document that a shell is given.

### R2: A line that is not a push gets no refusal that its one-line form does not get

This is about a line whose one-line form pushes nothing. A backslash and a line break that the shell keeps join nothing: in single quotes, at the end of a comment, after an escaped backslash, and in the text of a here-document with a quoted delimiter that no shell is given. So `echo # \` followed by a line with `git push` is judged as the push it is.

### R3: This work changes nothing about how a line with no continued line is judged

`push-behind-shell-syntax-seen.R3` also keeps how a plain push on one line is judged. R1 contradicts it only for a continued line, so this keeps the rest of its promise.

## Design

What the code does today, read on `main`. `push_folders` in `src/asdlc/domain/shell.py` puts two readings of a line together. `push_folder` splits the line at `&&`, `||`, `;`, `|` and every line break, so a continued push is cut into parts and none of them is found to be a push. The second reading, `read_pushes`, does read a continued push. When it finds one plain push that nothing moved, it marks it as not to be judged and leaves it to `push_folder`, which has no answer. So `_guard_hook` in `src/asdlc/cli.py` judges nothing. A continued push after a `cd` is judged today, because the second reading moved it.

- `src/asdlc/domain/shell.py`: `push_folders` takes out, before either reading, each backslash and line break that the shell drops, and both readings read the result. The one-line form then holds by construction (R1), for a line that the second reading gives up on too.
- What is taken out is what R1 and R2 say. `_as_read`, which `parts` uses, is not used as it is: it also drops comments and the bodies of here-documents, and the guard judges a push in a body that a shell is given.
- A line with nothing to take out reaches the two readings as it was (R3).
- The merge gate, `parts` and `commits_before_push` do not change.
- `tests/domain/test_shell.py` covers a push continued at each place R1 names, each form of R2, and that a continued line and its one-line form give the same answer.

`push-behind-shell-syntax-seen.R3` is ended, and R1 and R3 take its place.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A line that is not a push is not judged. | R2 for what continuing a line adds. Not met for text that today's reading takes for a push in the one-line form, which a continued line now gets too (C2) |

## Open questions from intent

### Q1: Does the merge gate read a continued line the same way?
- answer: answered

From the code: yes. `_merge_hook` in `src/asdlc/cli.py` reads a line with `parts`, which drops backslash line breaks outside single quotes before it splits the line. Run on 2026-12-26 on `main`, `parts` and `acts` found the push to `main` in a push continued before `push`, before the remote, before the ref, inside `git` and inside `push`. So this work does not change the merge gate.

## Areas of concern

### C1: Another requirement in force says a push gets the verdict it got before
- owner: Bruk Habtu

`guard-judges-what-is-pushed.R5` says that its work changes nothing about how a push that sends only the checked-out branch, to the same name, is judged. A continued push of that kind is not judged today and is judged under R1. A requirement ends one requirement, and R1 ends `push-behind-shell-syntax-seen.R3`, which is about whether a plain push is judged at all. Proposed: read `guard-judges-what-is-pushed.R5` as a promise about what that work changed, and leave it in force. The other choice is a further requirement here that replaces it.

### C2: Text that today's reading takes for a push is refused when continued too
- owner: Bruk Habtu

`push_folder` splits a line at `;`, `|`, `&&` and line breaks without minding quotes or here-documents. So it takes `echo "x; git push; y"`, and a `git push` line in the body of a here-document given to `cat`, for pushes. Under R1 the continued forms of such lines get the same answer, among them some that are not judged today, such as that `echo` continued inside `push`. On a branch the guard denies, they are then refused. This conflicts with the intent's constraint as written. `push-behind-shell-syntax-seen.C6` accepts the same for lines that are not continued. Proposed: accept it here too, as R2 says. The other choice is to change which text `push_folder` takes for a push, and C6 there records that no safe rule for that was found.
