---
kind: spec
---
# Spec: A push continued onto a second line is not judged

## Requirements

In these requirements a continued line is one that ends in a backslash and a line break that the shell which runs the line drops. The one-line form of a line is the same line with each such backslash and line break taken out.

### R1: A push written over continued lines is judged as the same push written on one line
- replaces: push-behind-shell-syntax-seen.R3

It gets every refusal that its one-line form gets: it is judged in the same checkout, and taken to send the same. A refusal that it already gets without this work stays. This holds wherever the line is continued: between words, inside a word such as `git` or `push`, and after the last word. It holds too for a push in a here-document that is written on `bash`, `sh` or `zsh` reading its script from it.

It holds for a push that the second reading of `push_folders` finds, and for a line that reading cannot read to its end. A continued push that only `push_folder`'s splitting would take for one, on a line the second reading does read, is judged as it is without this work (C2).

### R2: A line that is not a push gets no refusal that it does not get today

This is about a line that pushes nothing and that the second reading reads to its end. Among them are quoted words and the body of a here-document that no shell is given, however they are continued.

A backslash and a line break that the shell keeps join nothing: in single quotes, at the end of a comment, after an escaped backslash, and in the text of a here-document with a quoted delimiter that no shell is given. So `echo # \` followed by a line with `git push` is judged as the push it is.

### R3: This work changes nothing about how a line with no continued line is judged

`push-behind-shell-syntax-seen.R3` also keeps how a plain push on one line is judged. R1 contradicts it only for a continued line, so this keeps the rest of its promise.

## Design

What the code does today, read on `main`. `push_folders` in `src/asdlc/domain/shell.py` puts two readings of a line together. `push_folder` splits the line at `&&`, `||`, `;`, `|` and every line break, so a continued push is cut into parts and none of them is found to be a push. The second reading, `read_pushes`, does read a continued push. When it finds one plain push that nothing moved, it marks it as not to be judged and leaves it to `push_folder`, which has no answer. So `_guard_hook` in `src/asdlc/cli.py` judges nothing. A continued push after a `cd` is judged today, because the second reading moved it.

- `src/asdlc/domain/shell.py`: `push_folders` still gives what it gives today for the line as written. For a line with a continued line in which the second reading finds a push, it gives as well what it gives for the one-line form. Both are judged, so nothing judged today is lost, and the one-line form's answer is among them (R1).
- A line in which the second reading reads to its end and finds no push gets today's answer alone (R2). A line it cannot read to its end, or that takes too much reading, gets the one-line form's answer too (R1). `read_pushes` gives nothing both for that and for no push, so it has to say which.
- What is taken out to make the one-line form is each backslash and line break that the shell drops. `_as_read`, which `parts` uses, is not used as it is: it also drops comments and the bodies of here-documents, and the guard judges a push in a body that a shell is given.
- A line with no continued line gets today's answer alone (R3).
- The merge gate, `parts` and `commits_before_push` do not change.
- `tests/domain/test_shell.py` covers a push continued at each place R1 names, that the answer for it holds that of its one-line form, each form of R2, and a continued line that the second reading cannot read.

`push-behind-shell-syntax-seen.R3` is ended, and R1 and R3 take its place.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A line that is not a push is not judged. | R2: continuing a line adds no refusal to one that pushes nothing. Not met for a line that the second reading cannot read to its end, where text may be taken for a push (C2). Text that today's reading takes for a push on a line as written is judged as today, under `push-behind-shell-syntax-seen.C6` |

## Open questions from intent

### Q1: Does the merge gate read a continued line the same way?
- answer: answered

From the code: yes. `_merge_hook` in `src/asdlc/cli.py` reads a line with `parts`, which drops backslash line breaks outside single quotes before it splits the line. Run on 2026-12-26 on `main`, `parts` and `acts` found the push to `main` in a push continued before `push`, before the remote, before the ref, inside `git` and inside `push`. So this work does not change the merge gate.

## Areas of concern

### C1: Another requirement in force says a push gets the verdict it got before
- owner: Bruk Habtu

`guard-judges-what-is-pushed.R5` says that its work changes nothing about how a push that sends only the checked-out branch, to the same name, is judged. A continued push of that kind is not judged today and is judged under R1. A requirement ends one requirement, and R1 ends `push-behind-shell-syntax-seen.R3`, which is about whether a plain push is judged at all.

**Decided 2026-12-26 by an agent in the owner's place:** read `guard-judges-what-is-pushed.R5` as a promise about what that work changed, and leave it in force.

Reason: it judges no push more weakly, and refuses nothing that is not a push.

Not taken: a further requirement here that replaces it.

### C2: Telling a continued push from text leaves some pushes unjudged
- owner: Bruk Habtu

`push_folder` splits a line at `;`, `|`, `&&` and line breaks without minding quotes or here-documents. So it takes `echo "x; git push; y"`, and a `git push` line in the body of a here-document given to `cat`, for pushes. Reading the one-line form of every line with it would refuse the continued forms of such text, some of which are not refused today, such as that `echo` continued inside `push`.

**Decided 2026-12-26 by an agent in the owner's place:** read the one-line form only where the second reading finds a push, or cannot read the line to its end.

Reason: it refuses no new text on a line that can be read, and no push is judged more weakly than today. Where the line cannot be read, nothing shows that it pushes nothing, so it is judged: the one case where new text can be refused.

The cost: a continued push that reaches a shell in a way the second reading does not follow, such as `cat <<EOF | bash` or `source /dev/stdin <<EOF`, stays unjudged, as it is today, though its one-line form is judged.

Not taken: reading the one-line form of every line, which judges those pushes and refuses the text above on a branch the guard denies, against the intent's constraint; leaving a line that cannot be read unjudged, which can let a push through.
