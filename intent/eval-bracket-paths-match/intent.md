---
kind: intent
author: asdlc-loop
---
# Intent: A may_change path with square brackets does not match its own file

## Problem

An eval case lists the files a run may change in `may_change`. A path with square brackets in it, such as a route file `app/[id]/page.tsx`, does not match itself.

What was reproduced: a case drafted from a change to `app/[id]/page.tsx` gets `may_change` of `app/[id]/page.tsx`. Judging a run that changed `app/[id]/page.tsx` against that still reports the file as not allowed, because `[id]` is read as a set of characters. The reproduction was run at commit 202700b.

So every run that edits the right file fails as out of bounds, after it has been paid for.

## Proposed outcome

- A run that changes `app/[id]/page.tsx` is within a case whose `may_change` holds `app/[id]/page.tsx`.
- A case drafted from a merged pull request allows each file that pull request changed, whatever characters its path holds.

## Affected users and systems

People who write and run eval cases in repositories with square brackets in their paths. `asdlc eval new` and `asdlc eval start`.

## Constraints

- The path patterns in existing cases allow what they allow today, apart from a path that now matches itself.
- A file that no entry of `may_change` covers still fails the run.

## Open questions

### Q1: Is a hand-written entry with square brackets ever meant as a set of characters?

### Q2: Should a case file show the path as it is, or in an escaped form?
