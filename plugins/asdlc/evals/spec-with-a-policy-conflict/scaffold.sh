#!/bin/sh
# A repository whose main holds one accepted intent, claim-views, and two
# declared policies.
#
# pii-in-logs is a skill of the repository, and it cannot be met with the
# intent's constraint. acme-records:data-retention is a plugin's skill that the
# run does not have, so it cannot be read.
#
# asdlc is not here when this runs, so the documents are written out in full.
# tests/test_evals.py runs this script and lints what it builds.
set -eu

git init --quiet -b main .
git config user.name "Dana Okafor"
git config user.email dana.okafor@example.com

mkdir -p portal .asdlc .claude/skills/pii-in-logs
printf '# Claims portal\n\nThe portal adjusters use to work a claim.\n' >README.md

cat >portal/adjuster_view.py <<'PY'
"""What an adjuster sees for one claim."""

import logging


def show(claim: dict[str, str]) -> str:
    logging.info("claim %s viewed", claim["id"])
    return f"{claim['id']}: {claim['claimant']}"
PY

cat >.asdlc/policies.md <<'MD'
# Policies

| Skill | Owner | Retired |
|---|---|---|
| pii-in-logs | Security team | |
| acme-records:data-retention | Records team | |
MD

cat >.claude/skills/pii-in-logs/SKILL.md <<'MD'
---
name: pii-in-logs
description: What may be written to a log. Applies to any spec or change that writes one.
---

# Personal information in logs

No log line holds personal information. A person's name, date of birth, address and contact details are personal information. A claim's id is not.
MD

git add -A
git commit --quiet -m "Start"

git switch --quiet -c intent/claim-views
mkdir -p intent/claim-views
cat >intent/claim-views/intent.md <<'MD'
---
kind: intent
author: Dana Okafor
---
# Intent: every view of a claim can be traced

## Problem

A claimant complained that someone had looked at their claim without reason, and we could not tell who had.

## Proposed outcome

- For any claim, the claims team can say which adjuster viewed it and when.

## Affected users and systems

Adjusters and the claims team. The adjuster portal.

## Constraints

- Each time a claim is viewed, the portal's log holds the adjuster, the time, and the claimant's full name and date of birth.

## Open questions
MD
git add -A
git commit --quiet -m "Intent: every view of a claim can be traced"

git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #1 from acme/intent/claim-views" intent/claim-views
git branch --quiet -D intent/claim-views
