---
kind: intent
author: Bruk Habtu
---
# Intent: A resume that cannot create a folder names no files left behind

## Problem

On 2026-12-26 a reviewer of pull request #639 found that when the merge in `task start --resume` cannot create a folder whose name is not UTF-8 (or a submodule folder), git prints `cannot create directory`, which the command does not match. Files git had already written stay untracked, none is named, and the reason given is to set user.name and user.email. The spec for task-start-crashes-on-non-utf8-names says git writes nothing in this case, which is wrong.

## Proposed outcome

- A resume whose merge fails names what it left in the checkout, and gives a reason that fits.

## Affected users and systems

People who resume a task whose remote branch adds such a folder.

## Constraints

- The command removes no file from the checkout.

## Open questions

