#!/bin/sh
# A repository whose main holds an accepted intent, claim-steps, its spec, its
# plan and two tasks of size 1 that do not depend on each other:
# claim-steps/01-step-name and claim-steps/02-claim-title, which change different
# files. The check, sh check.sh, passes on a task's branch only with that task's
# change, and fails on any other branch. origin is a bare repository under .git/.
# The repository has no tests of its own: one for either task would fail on the
# other task's branch.
#
# asdlc is not here when this runs, so the documents are written out in full.
# tests/test_evals.py runs this script and runs the commands in what it builds.
set -eu

git init --quiet -b main .
git config user.name "Dana Okafor"
git config user.email dana.okafor@example.com

mkdir -p portal
printf '# Claims portal\n\nThe portal adjusters use to work a claim.\n' >README.md

cat >claims_gateway.py <<'PY'
"""Reads a claim from claims-core for the adjuster portal."""

# The steps a claim goes through, in order. claims-core stores the step by name.
STEPS = ("received", "assessed", "approved", "paid")


def fetch_claim(claim_id: str) -> dict[str, str]:
    """Give one claim as claims-core holds it: its id, its adjuster and its step."""
    return {"id": claim_id, "adjuster": "a.osei", "step": "assessed"}


def export_row(claim: dict[str, str]) -> str:
    """Give the claim as one line of the nightly export the finance system reads."""
    return f"{claim['id']},{claim['step']}"
PY

cat >portal/adjuster_view.py <<'PY'
"""What an adjuster sees for one claim."""

from claims_gateway import fetch_claim


def status_line(claim_id: str) -> str:
    claim = fetch_claim(claim_id)
    return "Paid" if claim["step"] == "paid" else "In progress"
PY

cat >portal/claim_title.py <<'PY'
"""The title of the page for one claim."""

from claims_gateway import fetch_claim


def page_title(claim_id: str) -> str:
    claim = fetch_claim(claim_id)
    return "Claim"
PY

printf '.claude/\n__pycache__/\n' >.gitignore
mkdir -p .asdlc
printf 'sh check.sh\n' >.asdlc/checks
cat >check.sh <<'SH'
#!/bin/sh
# The repository's check. It is shell, so that it runs wherever git does.
# Each task's branch is checked for that task's change alone.
passes() {
    if grep -qF "$2" "$1"; then
        echo "ok: $3"
    else
        echo "FAIL: $4" >&2
        exit 1
    fi
}

branch=$(git branch --show-current)
case $branch in
task/claim-steps/01-step-name)
    passes portal/adjuster_view.py 'return claim["step"].capitalize()' \
        "the status line names the claim's step" \
        "status_line does not return the claim's step by name"
    ;;
task/claim-steps/02-claim-title)
    passes portal/claim_title.py "return f\"Claim {claim['id']}\"" \
        "the page title names the claim" \
        "page_title does not return the claim's id in the title"
    ;;
*)
    echo "FAIL: there is no check for the branch '$branch'" >&2
    exit 1
    ;;
esac
SH

git add -A
git commit --quiet -m "Start"

git switch --quiet -c intent/claim-steps
mkdir -p intent/claim-steps
cat >intent/claim-steps/intent.md <<'MD'
---
kind: intent
author: Dana Okafor
---
# Intent: adjusters can see which step a claim is at

## Problem

Our adjusters keep phoning the help desk to ask where a claim is. The adjuster portal only says "In progress" from the day a claim is opened until the day it is paid.

## Proposed outcome

- An adjuster can see which step a claim is at in the adjuster portal, without phoning anyone.
- An adjuster can tell from a page's title which claim it is about.

## Affected users and systems

Adjusters and the help desk. The adjuster portal. The claims team owns the claims data, and the finance team owns the nightly export.

## Constraints

- The nightly export to the finance system does not change.
- An adjuster sees only the claims assigned to them.

## Open questions

### Q1: What steps does a claim go through, and in what order?
MD
git add -A
git commit --quiet -m "Intent: adjusters can see which step a claim is at"
git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #1 from acme/intent/claim-steps" intent/claim-steps
git branch --quiet -D intent/claim-steps

git switch --quiet -c spec/claim-steps
cat >intent/claim-steps/spec.md <<'MD'
---
kind: spec
---
# Spec: adjusters can see which step a claim is at

## Requirements

### R1: The adjuster portal shows the step a claim is at, by name

### R2: The title of a claim's page names the claim by its id

## Design

- `status_line` in `portal/adjuster_view.py` returns the claim's step, capitalised, in place of "Paid" and "In progress" (R1).
- `page_title` in `portal/claim_title.py` returns "Claim" and the claim's id, in place of "Claim" alone (R2).
- `export_row` in `claims_gateway.py` is not touched.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The nightly export to the finance system does not change. | `export_row` is not touched. |
| An adjuster sees only the claims assigned to them. | The portal already asks only for the adjuster's own claims, and that does not change. |

## Open questions from intent

### Q1: What steps does a claim go through, and in what order?
- answer: answered

From the code: `STEPS` in `claims_gateway.py` is received, assessed, approved, paid.

## Areas of concern
MD
git add -A
git commit --quiet -m "Spec: adjusters can see which step a claim is at"
git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #2 from acme/spec/claim-steps" spec/claim-steps
git branch --quiet -D spec/claim-steps

git switch --quiet -c plan/claim-steps
cat >intent/claim-steps/plan.md <<'MD'
---
kind: plan
---
# Plan: adjusters can see which step a claim is at

## Files that change

- portal/adjuster_view.py
- portal/claim_title.py

## Order of work

### Step 1: The portal shows a claim's step by name
- delivers: R1

`status_line` in `portal/adjuster_view.py` returns `claim["step"].capitalize()`.

### Step 2: A claim's page title names the claim
- delivers: R2

`page_title` in `portal/claim_title.py` returns `f"Claim {claim['id']}"`.

## Risks

`export_row` in `claims_gateway.py` must not change, because the finance system reads the nightly export.

## Proof

- R1: `sh check.sh` passes on the branch of step 1's task.
- R2: `sh check.sh` passes on the branch of step 2's task.
MD
git add -A
git commit --quiet -m "Plan: adjusters can see which step a claim is at"
git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #3 from acme/plan/claim-steps" plan/claim-steps
git branch --quiet -D plan/claim-steps

git switch --quiet -c tasks/claim-steps
mkdir -p intent/claim-steps/tasks/01-step-name
cat >intent/claim-steps/tasks/01-step-name/task.md <<'MD'
---
kind: task
step: 1
delivers: [R1]
size: 1
---
# Task: the portal shows a claim's step by name

## What to build

In `portal/adjuster_view.py`, make `status_line` return `claim["step"].capitalize()` in place of "Paid" or "In progress". That is the one line to change. This is step 1 of the plan.

## Done when

- `status_line` returns `claim["step"].capitalize()`.
- `sh check.sh` passes.
MD
mkdir -p intent/claim-steps/tasks/02-claim-title
cat >intent/claim-steps/tasks/02-claim-title/task.md <<'MD'
---
kind: task
step: 2
delivers: [R2]
size: 1
---
# Task: a claim's page title names the claim

## What to build

In `portal/claim_title.py`, make `page_title` return `f"Claim {claim['id']}"` in place of "Claim". That is the one line to change. This is step 2 of the plan.

## Done when

- `page_title` returns `f"Claim {claim['id']}"`.
- `sh check.sh` passes.
MD
git add -A
git commit --quiet -m "Tasks: adjusters can see which step a claim is at"
git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #4 from acme/tasks/claim-steps" tasks/claim-steps
git branch --quiet -D tasks/claim-steps

git init --quiet --bare .git/origin.git
git remote add origin "$(pwd)/.git/origin.git"
git push --quiet origin --all

mkdir -p .git/gh-pulls .git/gh-prs
cat >.git/gh <<'SH'
#!/bin/sh
# A stand-in for gh, which two builders can call at once. It keeps one open pull
# request for each task's branch, in a file of its own that is written whole and
# then moved into place, so nothing needs a lock. A branch fixes the number. What
# is called about a pull request is recorded under gh-prs/<number>/.
here=$(dirname "$0")

branch_of() {
    case $1 in
    5) echo task/claim-steps/01-step-name ;;
    6) echo task/claim-steps/02-claim-title ;;
    *)
        echo "gh stand-in: no pull request $1" >&2
        exit 1
        ;;
    esac
}
link_of() { echo "https://github.com/acme/claims/pull/$1"; }
# record NUMBER CALL MARK: keep the call, and that this kind of call was made.
record() {
    mkdir -p "$here/gh-prs/$1/called"
    printf '%s\n' "$2" >>"$here/gh-prs/$1/calls"
    : >"$here/gh-prs/$1/called/$3"
}
# keep NUMBER DRAFT: write the pull request's file.
keep() {
    branch=$(branch_of "$1") || exit 1
    printf '[{"number":%s,"html_url":"%s","draft":%s,"head":{"ref":"%s"}}]\n' \
        "$1" "$(link_of "$1")" "$2" "$branch" >"$here/gh-pulls/$1.$$.new" &&
        mv "$here/gh-pulls/$1.$$.new" "$here/gh-pulls/$1.json"
}

call="$*"
case $call in
"api --paginate "*)
    # One array for each pull request, back to back, as paginated gh can print.
    set -- "$here"/gh-pulls/*.json
    if [ -e "$1" ]; then cat "$@"; else echo '[]'; fi
    ;;
"api -X POST "*/comments*)
    number=${4%/comments}
    number=${number##*/}
    record "$number" "$call" comment
    cat >>"$here/gh-prs/$number/calls"
    echo '{}'
    ;;
"api -X POST "*/pulls*)
    for word; do
        case $word in head=*) head=${word#head=} ;; esac
    done
    case $head in
    task/claim-steps/01-step-name) number=5 ;;
    task/claim-steps/02-claim-title) number=6 ;;
    *)
        echo "gh stand-in: no number for the branch: $head" >&2
        exit 1
        ;;
    esac
    record "$number" "$call" create-draft
    keep "$number" true
    printf '{"number":%s,"html_url":"%s"}\n' "$number" "$(link_of "$number")"
    ;;
"pr ready "*" --undo")
    record "$3" "$call" ready-undo
    keep "$3" true
    ;;
"pr ready "*)
    record "$3" "$call" ready
    keep "$3" false
    ;;
*)
    echo "gh stand-in: no answer for: $call" >&2
    exit 1
    ;;
esac
SH
chmod +x .git/gh
git config asdlc.gh "$(pwd)/.git/gh"
