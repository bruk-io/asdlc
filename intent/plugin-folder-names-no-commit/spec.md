---
kind: spec
policies: [claudecode-authoring:authoring-hooks]
---
# Spec: The plugin installs its command when its folder names no commit

## Requirements

### R1: A plugin folder named for a commit gets the command of that commit, and one that names none gets the command of a release
- replaces: merged-changes-reach-installs.R2

This is for a folder outside a checkout. The release is the one the folder's own `scripts/install` names. Neither kind of folder reads where `main` is.

### R2: A folder that names no commit, once updated to a copy that names another release, gets that release's command at the next session start

### R3: A test fails when the release `scripts/install` names is not the version in `pyproject.toml`

### R4: asdlc added to claude.ai from knowhere gives a new cloud session a working `asdlc` command, with nothing installed by hand

### R5: The README says that a copy from claude.ai does not show its commit, and how to tell which release its command is

The part of the README that says how to tell a copy's commit says so too.

## Design

R1 to R3 are built: [#666](https://github.com/bruk-io/asdlc/pull/666) was merged before this spec was written. What is left is R5's change to the README.

- `plugins/asdlc/scripts/install` names a release, `v1.0.0`, which is a tag of this repository. It reads the folder's name as before. When that gives no commit of 12 or more hex digits, it installs `git+https://github.com/bruk-io/asdlc@<release>` instead of failing.
- claude.ai can update such a folder in place, under the same name. So the folder's `installed` marker holds the release. A session start removes a marker that holds another one, and installs again. A folder named for a commit keeps an empty marker and is installed once.
- `tests/test_install.py` holds the release to the version in `pyproject.toml`, and covers the install, an update in place, and an update that cannot install.
- The asdlc entry in knowhere's `.claude-plugin/marketplace.json` is pinned to `2f8bd6a`, the commit that holds this change. That is in another repository, and is merged.
- `README.md`, under "Getting changes", tells a person to read a copy's commit from its version or its folder's name. It gains a sentence: a copy from claude.ai shows neither, and `asdlc version` gives the release of its command.

Not chosen: the newest commit on `main`. The command would then change under a copy whose hooks and skills did not, which `merged-changes-reach-installs.R2` was written to stop.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A folder named for a commit still gets the command of that commit. | R1. |
| A checkout still installs from its working tree. | The design changes nothing for a checkout. It is recognised before the folder's name is read. |
| A session that cannot install its folder's command still uses the last one installed, and says so (`merged-changes-reach-installs.R4`). | That requirement stays in force, and a folder that names no commit takes the same path when its install fails. |

## Open questions from intent

### Q1: Which commit's command does a folder that names none get?
- answer: answered

The commit tagged with the release its `scripts/install` names. This is from the code merged in #666.

### Q2: How does a person find out which commit such a copy came from?
- answer: carried

To C2. R5 covers only the release of the command.

### Q3: Can a cloud session reach everything the install downloads?
- answer: answered

Yes, in the cloud environment that was tried. On 2027-01-01 a new cloud session of the requester's, with asdlc added from knowhere, printed `1.0.0` for `asdlc version` with nothing installed by hand. An environment that limits the network more is C3.

## Areas of concern

### C1: A copy's hooks and skills can be newer than its command
- owner: Bruk Habtu

`capture-intent.R12` says the `asdlc` a session runs is the one its plugin shipped. A copy that names no commit can be made from any commit after the release, and its command is still the release's. Both cannot hold once `src/` changes on `main` with no new release. At `2f8bd6a` they agree: `src/` has not changed since `v1.0.0`. Proposed: accept it, and move knowhere's pin only to a commit whose `src/` is the same as its release's. The other choice is for the copy to carry its commit in a file, which a commit cannot hold about itself, so something would have to write it when the plugin is packaged.

### C2: Nothing in a copy from claude.ai says which commit it came from
- owner: Bruk Habtu

knowhere's pin says which commit is offered now, and not which one a copy has. An eval run from such a copy records the folder's name, `asdlc`, under `merged-changes-reach-installs.R5`, and that tells no two copies apart. Proposed: accept it, since the release says which command ran.

### C3: A cloud session that cannot reach GitHub, PyPI or uv's Python downloads may have no command
- owner: Bruk Habtu

`merged-changes-reach-installs.R4` uses the last command installed, and a new cloud computer may have none. The session is then told why, and a push in a repository that uses asdlc is refused. Proposed: leave it so. The cloud environment's network settings are where it is fixed.

### C4: A release that is named before its tag is pushed cannot be installed
- owner: Bruk Habtu

`CLAUDE.md` says to push the tag when the change is on `main`. Until then, a copy made from that commit cannot install its command. knowhere's pin is moved by hand, so a copy from there is safe when the tag is pushed before the pin moves. Nothing checks that order.
