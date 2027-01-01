---
kind: plan
---
# Plan: The plugin installs its command when its folder names no commit

## Files that change

- README.md

## Order of work

### Step 1: The install gives a folder that names no commit a release's command
- delivers: R1, R2, R3, R4

This is on `main` already, through pull request #666, and the asdlc entry in knowhere is pinned to it. Nothing is left to change. Run its tests again and go on.

### Step 2: The README says what a copy from claude.ai shows
- delivers: R5

In `README.md`, under "Getting changes", after the paragraph that says how to tell which commit a copy is, say that a copy from claude.ai shows its commit in neither place, that `asdlc version` in a session gives the release of its command, and that its hooks and skills can be newer (C1). The paragraph under "Install" already says that such a copy gets a release's command, and stays as it is.

## Risks

- The README is part of what a checkout's install is built from, so a checkout installs again after this change. An installed copy does not change.
- The sentence says what C1 and C2 describe as things are now. If either is decided another way, it changes with that.

Neither step is risky. Step 2 changes only words.

## Proof

- **R1**: `tests/test_install.py`, `test_the_folders_commit_is_installed_once` and `test_a_folder_that_names_no_commit_installs_the_release_once`.
- **R2**: `tests/test_install.py`, `test_a_folder_updated_in_place_installs_the_new_release`.
- **R3**: `tests/test_install.py`, `test_a_folder_that_names_no_commit_installs_the_release_once`, which compares the release with the version in `pyproject.toml`.
- **R4**: a person adds asdlc from knowhere on claude.ai, starts a new cloud session and runs `asdlc version`. On 2027-01-01 it printed `1.0.0`.
- **R5**: a person reads "Getting changes" in `README.md`.
