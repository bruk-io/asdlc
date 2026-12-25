---
kind: intent
author: Bruk Habtu
---
# Intent: An installed copy gets merged changes

## Problem

A change merged to `main` does not reach an installed copy of the plugin by itself.

`plugin.json` names a version, and Claude Code keeps an installed copy until that string changes. The pull request that moved it to `2.0.1-dev` says so: "#115 (archive branches) and #116 (install tracks main) sat behind `2.0.0-dev`: `claude plugin update` reported nothing to do."

As read on one machine on 2026-12-24:

- The installed plugin was `2.0.1-dev`, from commit `ee09a0d`. `main` was at `202700b`, with the version at `2.0.2-dev`. The version had moved and the copy had not.
- That copy had no `building-a-task` skill, no `allow-merge` command and no merge gate, all of which were on `main`.
- Its `asdlc` command had been installed from `202700b`. The skills and hooks came from one commit and the command they call from another.
- The `asdlc` entry in the knowhere marketplace was pinned to `ee09a0d`.
- Auto-update had not been turned on for the `asdlc` marketplace. Claude Code leaves it off for a marketplace like this one until a user or an admin turns it on.

## Proposed outcome

- A change meant for installed copies reaches an installed copy.
- The skills, the hooks and the command of an installed copy come from one commit.
- A person can tell which commit an installed copy came from.
- A person with an installed copy can find out what they have to do to get changes.

## Affected users and systems

- A person who has the plugin installed from a marketplace.
- `plugin.json`, the install at session start, and the two marketplaces that list the plugin.
- The record of eval runs, which holds the plugin's version.

## Constraints

- An older `asdlc` elsewhere on `PATH` does not win over the plugin's (`capture-intent.R12`). That holds today. R12's title, that a session runs the one its plugin shipped, did not hold on the machine read: the command came from another commit.
- When `asdlc` is missing or fails, a push in a repository that uses asdlc is refused (`unaccepted-work-on-main.R11`).
- A session that cannot reach the repository keeps an `asdlc` that is already installed.
- Each eval run is recorded with the plugin version it ran.

## Open questions

### Q1: Is every merge to `main` meant for installed copies, or only what a person releases?

### Q2: Does an installed copy get changes with nothing done by its user, or when the user asks?

### Q3: Which marketplaces have to deliver them: this repository's, knowhere's, or both?

### Q4: Does anything need a version that a person can read and compare?
