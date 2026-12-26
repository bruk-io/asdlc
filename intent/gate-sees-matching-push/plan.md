---
kind: plan
---
# Plan: The merge gate does not see a matching push that moves main

## Files that change

- src/asdlc/domain/merge.py
- tests/domain/test_merge.py

## Order of work

### Step 1: Judge a matching push that the command itself asks for
- delivers: R1, R2, R3, R4, R5

All of it is in `src/asdlc/domain/merge.py`. `refusal`, `acts`, `src/asdlc/cli.py` and the hooks do not change: the merge gate already runs before every Bash command and refuses `Act.PUSH` without a grant.

- **A matching refspec (R1).** `_names_main` says yes to a refspec that is `:` after a leading `+` is taken off. Today it reads an empty destination and says no.
- **The `-c` settings.** `act` passes over git's own options with `_after_options(args, _GIT_VALUES)`, which drops them. Also collect the word after each `-c` among those options, stepping over them as `_after_options` does, so that the value of `-C` or `--git-dir` is never read as a setting. Hand the settings to `_push_moves`. `_after_options` itself does not change, because `_gh_merges` and `_switched` use it.
- **Reading a setting.** Split it at the first `=`. The section and variable names match in any case (`push.default`, `remote.<name>.push`). The remote's name, `origin`, matches in its own case.
- **The order in `_push_moves`.** A dry run first, then `--all`, `--mirror` and `--branches`, then the refspecs the command names, then `--tags`, all as today (R4, R5). After those, for a push that names no refspec:
  1. When the push names `origin` or names no remote, and there are `-c remote.origin.push=<refspec>` settings, judge those refspecs with `_names_main`, as if the command named them (R3). That answer is the answer.
  2. Otherwise, when the last `-c push.default=` given is `matching`, the push moves `main` (R2).
  3. Otherwise, as today: `(destination or branch) == MAIN`.
- **The remote a push names.** It is the first positional word. With none, it is the value of `--repo`, given as `--repo <name>` or `--repo=<name>`. `_push_moves` drops both forms of `--repo` today, so keep the value while reading the words.

Tests in `tests/domain/test_merge.py`, on a branch other than `main`:

- Add to `test_each_way_a_push_moves_main`: `git push origin :`, `git push origin +:`, `git -c push.default=matching push`, `git -c remote.origin.push=refs/heads/*:refs/heads/* push`, the same naming `origin`, with `:` as the setting's refspec, with `main` as its destination, and with the setting's section and variable names in another case.
- Add to `test_what_needs_no_grant`: `git -c push.default=matching push origin task/x`, `git -c remote.origin.push=refs/heads/*:refs/heads/* push origin task/x`, `git push --dry-run origin :`, `git -c push.default=matching push -n`, `git -c push.default=matching push --tags`, a `-c remote.origin.push=task/x` with no refspec, a later `-c push.default=current` after `matching`, and a `-c remote.origin.push` of every branch with `push other` and with `push --repo other`.

## Risks

- `git push` with nothing on the command line to say it matches stays unseen: `push.default` or `remote.<name>.push` in a configuration file, and `-c remote.<name>.push` for another remote when the push names none. The spec leaves these to an intent of its own (C2).
- A matching push with nothing to add to the remote's `main` is refused, although it moves nothing. The spec accepts this (C1).
- The design judges a `-c remote.origin.push` as named when the push names no remote. When git's default remote for that checkout is not `origin`, git does not use the setting. So `git -c remote.origin.push=task/x push` on `main`, refused today, would be let through there although it may move that remote's `main`. This was read from the design and has not been tried.
- A setting given another way, such as `--config-env` or `GIT_CONFIG_PARAMETERS`, is not read. The spec asks only for `-c`.
- There is one step, and its riskiest part is the order in `_push_moves`: a setting read before the named refspecs would refuse the pushes of R4.

## Proof

- R1: `tests/domain/test_merge.py`, `git push origin :` and `git push origin +:` give `Act.PUSH`.
- R2: `tests/domain/test_merge.py`, `git -c push.default=matching push` gives `Act.PUSH`.
- R3: `tests/domain/test_merge.py`, the `-c remote.origin.push` cases added to `test_each_way_a_push_moves_main` give `Act.PUSH`.
- R4: `tests/domain/test_merge.py`, the two pushes that name `task/x` need no grant.
- R5: `tests/domain/test_merge.py`, the two dry runs need no grant.
- All of them: `just check` exits 0.
