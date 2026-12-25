---
kind: task
step: 3
delivers: []
size: 5
---
# Task: Try the install behaviour the design assumes and record the answers

## What to build

Step 3 of `intent/merged-changes-reach-installs/plan.md`: try what the spec's design assumes and has not been tried (its C6). It changes no code.

The installs and updates use a throwaway Git-hosted marketplace and are run by Bruk Habtu, who owns C6, or by someone he names. Write the answers, with the commands that gave them, to `docs/plugin-update.md` (new), with no local path, account detail or secret. Try:

- For an entry with no version and a relative path: how long the plugin folder's name is, and whether it is the repository's commit or the last one that changed the plugin's folder. Change only a file outside that folder, update, and see whether there is a new folder.
- The same for a `git-subdir` entry.
- Whether a copy installed under a version updates to the entry once it names none.
- Whether `uv pip install` installs from `git+https://github.com/bruk-io/asdlc@<12 hex digits>`.

When an answer is not the one the spec's design assumes, stop with `asdlc task stop --message`, say on the pull request that it is not to be merged yet, and take it to the owner. The spec is changed on `spec/merged-changes-reach-installs`, not on a task branch, and the record is merged only once the spec on `main` agrees with it.

Size 5 because the answers depend on Claude Code's behaviour, outside this repository, and a person has to run the installs.

## Done when

- `docs/plugin-update.md` answers each of the four trials and gives the commands that gave each answer.
- The record holds no local path, account detail or secret.
- Each answer agrees with the spec on `main`.
