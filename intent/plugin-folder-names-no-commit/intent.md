---
kind: intent
author: Bruk Habtu
---
# Intent: The plugin installs its command when its folder names no commit

## Problem

I can't seem to use asdlc in a project on claude.ai. Work there runs in the cloud, and gets its plugins from my claude.ai account.

The latest asdlc would not install its command from there. Plugins that came through claude.ai were found on my Mac in a folder named for the plugin, not for a commit, and `merged-changes-reach-installs.R2` says a folder outside a checkout that names no commit installs nothing. I want that superseded.

knowhere is where I expect to get the plugin from, and its asdlc entry is pinned to `ee09a0d`, from 2026-12-05.

## Proposed outcome

- A session whose plugin folder names no commit has a working `asdlc` command.
- `merged-changes-reach-installs.R2` is no longer in force.
- asdlc can be added to claude.ai from knowhere, and its command works in a cloud session.

## Affected users and systems

- A person who uses asdlc through their claude.ai account, in the cloud or in a terminal the plugin syncs to.
- The install at session start.
- The asdlc entry in the knowhere marketplace.

## Constraints

- A folder named for a commit still gets the command of that commit.
- A checkout still installs from its working tree.
- A session that cannot install its folder's command still uses the last one installed, and says so (`merged-changes-reach-installs.R4`).

## Open questions

### Q1: Which commit's command does a folder that names none get?

### Q2: How does a person find out which commit such a copy came from?

### Q3: Can a cloud session reach everything the install downloads?
