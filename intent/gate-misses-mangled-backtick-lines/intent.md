---
kind: intent
author: Bruk Habtu
---
# Intent: Some mangled backtick lines get past the merge gate

## Problem

The change that reads backtick commands (pull request #586) closed a way past the merge gate, but a review on 2026-12-26 found a few contrived lines that bash or zsh run as a merge or a push and that the gate caught before the change and no longer does. One is `'`"`$(gh pr merge 1)`#"`'` as written in the review. The ones reduced need an unterminated quote or a comment inside a backtick pair, or a form only zsh has.

## Proposed outcome

- The gate refuses these lines again, or the spec says why it does not.

## Affected users and systems

Anyone who relies on the gate to stop Claude from merging.

## Constraints

- Ordinary commands that run no merge are not refused.

## Open questions

### Q1: Is a line that has to be mangled on purpose one the gate is meant to stop?
