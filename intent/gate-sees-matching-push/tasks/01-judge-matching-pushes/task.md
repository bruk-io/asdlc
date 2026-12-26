---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5]
size: 3
---
# Task: Judge a matching push that the command itself asks for

## What to build

The whole of step 1 of `intent/gate-sees-matching-push/plan.md`. All of the code is in `src/asdlc/domain/merge.py`, which decides what one command does to `main` from its own words. Today `acts` returns nothing for each of these, run with a branch other than `main` checked out, although each can move `main`:

- `git push origin :`
- `git push origin +:`
- `git -c push.default=matching push`
- `git -c remote.origin.push=refs/heads/*:refs/heads/* push`

Make each of them `Act.PUSH`. `refusal`, `acts`, `src/asdlc/cli.py` and the hooks do not change: the merge gate already runs before every Bash command and refuses `Act.PUSH` without a grant.

- **A matching refspec (R1).** `_names_main` says yes to a refspec that is `:` after a leading `+` is taken off. Today it reads an empty destination and says no.
- **The `-c` settings.** `act` passes over git's own options with `_after_options(args, _GIT_VALUES)`, which drops them. Also collect the word after each `-c` among those options, stepping over them as `_after_options` does, so that the value of `-C` or `--git-dir` is never read as a setting. Hand the settings to `_push_moves`. `_after_options` itself does not change, because `_gh_merges` and `_switched` use it.
- **Reading a setting.** Split it at the first `=`. The section and variable names match in any case (`push.default`, `remote.<name>.push`). The remote's name, `origin`, matches in its own case.
- **The order in `_push_moves`.** A dry run first, then `--all`, `--mirror` and `--branches`, then the refspecs the command names, then `--tags`, all as today (R4, R5). A setting read before the named refspecs would refuse the pushes of R4. After those, for a push that names no refspec:
  1. When the push names `origin` or names no remote, and there are `-c remote.origin.push=<refspec>` settings, judge those refspecs with `_names_main`, as if the command named them (R3). Each setting is one refspec. That answer is the answer.
  2. Otherwise, when the last `-c push.default=` given is `matching`, the push moves `main` (R2).
  3. Otherwise, as today: `(destination or branch) == MAIN`.
- **The remote a push names.** It is the first positional word. With none, it is the value of `--repo`, given as `--repo <name>` or `--repo=<name>`. `_push_moves` drops both forms of `--repo` today, so keep the value while reading the words.

Left out, as the spec and the plan say: a matching push set in git's configuration files (C2), a setting given with `--config-env` or `GIT_CONFIG_PARAMETERS`, and comparing branches to let through a matching push with nothing to add to `main` (C1).

Tests go in `tests/domain/test_merge.py`, on a branch other than `main`:

- Add to `test_each_way_a_push_moves_main`: `git push origin :`, `git push origin +:`, `git -c push.default=matching push`, `git -c remote.origin.push=refs/heads/*:refs/heads/* push`, the same naming `origin`, with `:` as the setting's refspec, with `main` as its destination, and with the setting's section and variable names in another case.
- Add to `test_what_needs_no_grant`: `git -c push.default=matching push origin task/x`, `git -c remote.origin.push=refs/heads/*:refs/heads/* push origin task/x`, `git push --dry-run origin :`, `git -c push.default=matching push -n`, `git -c push.default=matching push --tags`, a `-c remote.origin.push=task/x` with no refspec, a later `-c push.default=current` after `matching`, and a `-c remote.origin.push` of every branch with `push other` and with `push --repo other`.

## Done when

- `git push origin :` and `git push origin +:` give `Act.PUSH` (R1).
- `git -c push.default=matching push` gives `Act.PUSH` (R2).
- `git -c remote.origin.push=refs/heads/*:refs/heads/* push` gives `Act.PUSH`, as do the other `-c remote.origin.push` cases listed for `test_each_way_a_push_moves_main` (R3).
- `git -c push.default=matching push origin task/x` and `git -c remote.origin.push=refs/heads/*:refs/heads/* push origin task/x` need no grant (R4).
- `git push --dry-run origin :` and `git -c push.default=matching push -n` need no grant (R5).
- Each case listed under the tests is in `tests/domain/test_merge.py`.
- `just check` exits 0.
