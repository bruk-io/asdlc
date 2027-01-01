---
kind: intent
author: Bruk Habtu
---
# Intent: Review intents and other asdlc documents in Claude Desktop

## Problem

We need help reviewing things like intents. The requester wants to do that in Claude Desktop: read an intent there, and accept and merge the items that need their input.

Their suggestion is "an mcp ui app that claude desktop can use in order to help us review things like intents and whatnot", "driven with the asdlc cli".

## Proposed outcome

- A user can open an intent in Claude Desktop and read it.
- Things like requirements are highlighted in the text, the way syntax is highlighted in code.
- A mention of another asset is a link to that asset, without anyone adding the link by hand.
- Each item that needs the user's input has an accept and merge button, and pressing it accepts and merges that item.
- The app can run locally.
- The app can be deployed to a cloud environment, such as a Cloudflare Worker or a container.

## Affected users and systems

The people who review intents and other documents. Claude Desktop, the `asdlc` command, and the cloud environment the app is deployed to.

## Constraints

- The app is driven with the `asdlc` command.
- The same app works both locally and deployed.

## Open questions

### Q1: Which items besides intents can be reviewed in the app?

### Q2: Besides requirements, what is highlighted, and which assets are linked?

### Q3: Can a user send an item back or comment on it in the app, or only accept and merge it?

### Q4: May Claude ever accept and merge through the app, or only a person pressing the button?

### Q5: Who can use a deployed app, and whose name is a merge made under?

### Q6: Does the app show one repository or several?

### Q7: How will the requester judge that the app worked?
