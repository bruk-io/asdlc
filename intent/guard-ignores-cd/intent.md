---
kind: intent
author: Bruk Habtu
---
# Intent: A push after a cd is judged in the checkout it pushes from

## Problem

The guard hook runs before `git push` and judges the folder the command pushes from. It reads that folder from `git -C <folder>` and does not follow a `cd`. So for `cd <clone> && git push` it judges the session's own folder instead: the branch being pushed goes up unjudged, or the push is refused for what another checkout holds.

`asdlc.domain.shell.push_folder` returns an empty folder for `cd /x/repo && git push -u origin spec/a` and `/x/repo` for `git -C /x/repo push`.

## Proposed outcome

- A push that changes folder first is judged on what it pushes, or is refused with the reason.

## Affected users and systems

Anyone with the plugin whose agent works in more than one checkout.

## Constraints

- A push from the session's own folder is judged as now.

## Open questions

### Q1: When the folder cannot be worked out, should the push be refused?
