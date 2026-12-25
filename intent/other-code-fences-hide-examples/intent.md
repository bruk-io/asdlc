---
kind: intent
author: asdlc-loop
---
# Intent: Example headings inside '~~~' or four-backtick fences are read as real ones and fail a valid spec

## Problem

An example heading inside a `~~~` fence or a four-backtick fence is read as a real one, and a spec that is otherwise valid fails lint.

- A `~~~` block containing `### R1: example` gives a numbering finding, `[1, 1]`.
- A four-backtick `md` block wrapping a three-backtick block with `### R7: example` gives `[1, 7]`, and a requirement that does not exist, `a.R7`, is listed.

It fails loudly, and a plain three-backtick fence works around the `~~~` case, so the impact is small.

## Proposed outcome

- A heading inside a `~~~` fence is not read as a heading or a requirement.
- A heading inside a four-backtick fence, including one that wraps a three-backtick block, is not read as a heading or a requirement.

## Affected users and systems

People who write documents under `intent/` with examples in them, `asdlc document check` and `asdlc requirement list`.

## Constraints

- A heading inside a three-backtick fence is still read as text.
- A heading outside any fence is still read.

## Open questions

### Q1: Is this handled together with the intent about inline triple backticks and unclosed fences (pull request 195)?
