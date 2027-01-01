---
kind: intent
author: Bruk Habtu
---
# Intent: Review intents and other asdlc documents in Claude Desktop

## Problem

We need help reviewing things like intents. The requester wants to do that in Claude Desktop: read an intent there, and accept and merge the items that need their input.

Their suggestion is "an mcp ui app that claude desktop can use in order to help us review things like intents and whatnot", "driven with the asdlc cli".

## Proposed outcome

- A user can open an intent, a spec, a plan, a task or the closing of an intent in Claude Desktop and read it.
- Things like requirements are highlighted in the text, the way syntax is highlighted in code.
- A mention of another asset is a link to that asset, without anyone adding the link by hand.
- Each item that needs the user's input has an accept and merge button, and pressing it accepts and merges that item.
- A user can also comment on an item or send it back.
- A user can manage, in the app, the asdlc artifacts that the agent generates. This is how the requester will judge that it worked.
- The app can run locally.
- The app can be deployed to a cloud environment, such as a Cloudflare Worker or a container. This can be the last thing done.
- The first milestone works with one repository. The app should be able to work with several after that.

## Affected users and systems

The people who review intents and other documents. Claude Desktop, the `asdlc` command, the user's GitHub account, and the cloud environment the app is deployed to.

## Constraints

- The app is driven with the `asdlc` command.
- The same app works both locally and deployed.
- For now, only a person can accept and merge through the app, never Claude.
- For now, a deployed app belongs to one person: it is their own deployment and it uses their GitHub account.

## Open questions

### Q1: Besides requirements, what is highlighted, and which assets are linked?

The requester says this will need to be discovered.

### Q2: Are pull requests that hold code reviewed in the app too, or only the ones that hold asdlc documents?
