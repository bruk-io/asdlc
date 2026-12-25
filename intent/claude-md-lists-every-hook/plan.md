---
kind: plan
---
# Plan: CLAUDE.md says hooks.json registers three hooks and leaves out the merge gate

## Files that change

- CLAUDE.md

## Order of work

### Step 1: Name what hooks.json registers
- delivers: R1, R2, R3

In the Layout section of `CLAUDE.md`, in the `plugins/asdlc/` entry, rewrite the sentence that starts "`hooks/hooks.json` registers three hooks". Name each command that `plugins/asdlc/hooks/hooks.json` registers and when it runs, and the hooks module `register.tsx` behind `/asdlc`. Give no count.

## Risks

The specs for `push-behind-shell-syntax-seen` and `merged-changes-reach-installs` plan changes to `hooks.json`, so the sentence is written from the file as it is on `main` when this is built. No behaviour changes.

## Proof

The spec adds no test. Each is checked by reading the sentence against `plugins/asdlc/hooks/hooks.json` in the pull request.

- R1: every command in the file is named in the sentence with when it runs.
- R2: the sentence names `register.tsx` and `/asdlc`.
- R3: the sentence has no count, and each thing it says is in the file.
