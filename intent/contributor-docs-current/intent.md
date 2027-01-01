---
kind: intent
author: Bruk
---
# Intent: Contributor documentation is current, clean and professional

## Problem

The documentation for dev contributors should be up to date, clean and professional. Today it is not:

- The contributor docs have no clear starting point. The contributor part of `README.md` is a short section near the end of a long file that is mostly about using the plugin, and it does not say that a contributor needs `just`.
- `REVIEW.md` holds the rules for reviewing a pull request, and neither `README.md` nor `CLAUDE.md` mentions it.
- A few facts in `README.md` are wrong:
  - It does not say that CI lints this repository's own `intent/` documents, which `just check` does not do. A change can pass `just check` locally and still fail in CI.
  - It says there are four document templates, and there are five.
  - Its table of commands leaves out `asdlc eval new`.

In scope is what a contributor needs to set up, make a change, check it and get it reviewed: the contributor parts of `README.md`, `CLAUDE.md`, `REVIEW.md`, and the factual errors above.

Out of scope are the rest of the README's user guide, `docs/`, `fun/build-log/`, the skills and the existing documents under `intent/`.

Bruk suggested: "I think it might make sense to have a contributing md". There is no `CONTRIBUTING.md` today.

## Proposed outcome

- A person or an AI agent new to the repository can get from a clone to a pull request that passes CI using only the docs.
- Every command and fact in the contributor docs matches the code.
- The factual errors listed above are corrected.
- Bruk reads the docs and says they read like Bruk's own writing.

## Affected users and systems

- People who contribute to this repository.
- AI agents that work in this repository.
- `README.md`, `CLAUDE.md` and `REVIEW.md`.

## Constraints

- The docs are written using Bruk's writing style skill, requested as `writing:brukstyle` and installed as `bruk-style:writing-as-bruk`.
- The meaning of every rule in `CLAUDE.md` and `REVIEW.md` stays the same.
- The code, hooks and checks behave as they do now.

## Open questions
