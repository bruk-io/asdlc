---
kind: spec
---
# Spec: First-pass CI picks the parent when two commits share a committer second

## Requirements

### R1: Of commits sharing the latest committer second, first-pass CI judges the one the others do not build on

This is about a build's commits made by the time its pull request was first ready. Where several of them hold the latest committer second, the one judged is not an ancestor of another of them, in whichever order the timeline lists them.

### R2: Where one commit alone holds the latest committer second, first-pass CI judges that commit

Of a build's commits made by the time its pull request was first ready, as in R1.

### R3: A commit dated after the pull request was first ready is not judged

### R4: `asdlc measure show first-pass-ci` on this repository lists pull request #114

## Design

`first_ready_commit` in `src/asdlc/domain/measures.py` keeps its filter: the `committed` events dated no later than the first ready time. It then takes those that share the latest time. Today it takes the first of them the timeline lists.

GitHub's timeline gives each commit its parents. Read for #114 on 2026-12-25, it listed 25ac9cd8 and then 1b88579e, both dated 2026-12-03T02:34:15Z, and gave 25ac9cd8 as the parent of 1b88579e. So the parent links, and not the order of the list, say which is the head:

- `src/asdlc/io/github.py`: a timeline row carries the ids of a commit's parents. It already reads how many there are, to say whether the commit is a merge.
- `src/asdlc/domain/measures.py`: `Event` holds those ids. Among the tied commits, `first_ready_commit` drops each one that another of them descends from, following parents through the commits on the timeline.
- Where more than one is left, none building on another, it takes the last one the timeline lists (see C1).
- `tests/domain/test_measures.py` and `tests/io/test_github.py` cover both.

`src/asdlc/cli.py` builds each `Event` from its row and needs no change of its own.

Taking the last of the tied commits in timeline order would be a smaller change. It was not chosen, because it rests on the order of the list, which nothing in this repository establishes.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A build whose commits have different committer times is judged on the same commit as today. | R2: the parent links are used only to choose between commits that share the latest time |
| A commit made after the pull request was first ready is not the one judged. | R3: the filter on commit time is unchanged, and the tie is broken among what it keeps |

## Open questions from intent

## Areas of concern

### C1: Tied commits where neither builds on the other are chosen by timeline order
- owner: asdlc-loop

A rewritten branch could leave two commits with the same committer second and no line of parents between them. The parent links then do not say which was the head. The design takes the last one listed, which has not been tried against GitHub. No such case has been seen. The owner is the intent's author.

Decided 2026-12-25 by an agent in the owner's place: accept the design and judge the last one listed. It still judges a commit of the latest second, and the pull request stays in the measure. Not taken: leaving such a pull request out of the measure, which would drop it with nothing said, the fault the intent reports.

### C2: A commit dated before the first ready time but pushed after it is still judged
- owner: asdlc-loop

The code dates a commit by its committer time and reads no push time. A commit made before the pull request was first ready and pushed afterwards is judged, although it was not the head then. This is so today and this spec does not change it. Where such a commit ties with the head of that time and builds on it, R1 picks the later one, which is short of the intent's outcome of judging the head. The proposal is to accept this limit. The owner is the intent's author.

Decided 2026-12-25 by an agent in the owner's place: accept the limit. It is how the measure works today, and the tied case needs a late push and a shared second together. Not taken: dating commits by when they were pushed, which needs a source the code does not read and would change which commit is judged in builds with no tie.
