---
kind: intent
author: Bruk Habtu
---
# Intent: Nothing reaches main unless a person accepted it

## Problem

A document is accepted when it is on `main`, and nothing here stops an agent from putting work there.

The rules on `main` do not require a pull request. Nothing blocks `gh pr merge`. When the install failed, the guard that runs before a push lets the push through.

The requester's rule for who may merge: "only if i give explicit instructions that one agent may act in my place."

In the same work, the plugin's install runs again after `/clear` and after compaction.

## Proposed outcome

- An agent that has no explicit instruction from the requester to act in their place cannot merge a pull request.
- An agent that the requester has explicitly told to act in their place can merge.
- An instruction given to one agent does not let another merge.
- An agent with no such instruction cannot put work on `main` by pushing.
- A push is not let through unguarded because the install failed.
- The install does not run again after `/clear` or after compaction.

## Affected users and systems

- The requester, who accepts work by merging it.
- Agents working in a repository that uses asdlc.
- The plugin's hooks and the guard.

## Constraints

## Open questions

### Q1: How does the requester give the instruction, so that it can be told apart from an agent saying it was given?

### Q2: How long does an instruction last, and what does it cover: one pull request, one piece of work, or a whole session?

### Q3: What must not break?

### Q4: How will the requester judge that it worked?

### Q5: Is requiring a pull request on `main` part of this work, or a setting the requester makes by hand?
