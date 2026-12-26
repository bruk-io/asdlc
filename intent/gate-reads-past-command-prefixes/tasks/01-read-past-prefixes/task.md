---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 3
---
# Task: Read past a prefix's options, a path to env or nice, and elif

## What to build

Step 1 of the plan, `intent/gate-reads-past-command-prefixes/plan.md`, the whole of it. The merge gate does not find the program behind a prefix with an option, a path to `env`, `nice` or `elif`, so a push or merge there is not refused.

All of the source change is to what `_unwrapped` drops, in `src/asdlc/domain/shell.py`. `parts` calls it on each command before `acts` in `src/asdlc/domain/merge.py` takes the first word for the program.

- Add `elif` to `_BEFORE`.
- Take `command` and `env` out of `_BEFORE`, and `time` out of `_BEFORE_TOO`. Read them, and `nice`, as the entries of `_WRAPPERS` are read: the prefix and its options are dropped, and none has a word of its own before the command it runs. `-u` and `--unset` of `env`, and `-n` and `--adjustment` of `nice`, take the word after them. So does a group of short options of `env` that ends in `u`, such as `-iu`. Assignments after the options of `env` are dropped as they are today.
- `env` and `nice` are also known by the last part of a path, so `/usr/bin/env` and `/usr/bin/nice` are read as they are. `command` and `time` are matched by the whole word only.
- `env` with `-C` or `--chdir` drops `env` alone and stops there, so the option is taken for the program and nothing after it is judged, as today. This covers `-C` written alone, joined to its folder (`-C<folder>`) or in a group (`-iC`), and `--chdir` and `--chdir=<folder>`. A `C` after a `u` in a group is part of the name that `-u` unsets, not this option.
- `command` with `v` or `V` among its options, alone or in a group such as `-pv`, drops `command` alone and stops there in the same way.

`acts`, `refusal`, `programs` and `plugins/asdlc/hooks/hooks.json` do not change. `programs` shares nothing with this reading.

Tests in `tests/domain/test_shell.py`, on the words `parts` gives:

- `git push` behind each of `env -u GH_TOKEN`, `env --unset GH_TOKEN`, `env -iu GH_TOKEN`, `env -i`, `command -p`, `time -p`, `/usr/bin/env`, `nice`, `nice -n 5`, `nice --adjustment 5` and `/usr/bin/nice` gives a command whose words start at `git`.
- `if false; then :; elif git push; then :; fi` gives a command whose words are `git push`.
- `command -v git push` and `command -V gh pr merge 1` give no command that starts with `git` or `gh`.

Tests in `tests/domain/test_merge.py`:

- With `task/x` checked out, each of these gives a push: `env -u GH_TOKEN git push origin main`, `command -p git push origin main`, `time -p git push origin main`, `/usr/bin/env git push origin main`, `nice git push origin main` and `if false; then :; elif git push origin main; then :; fi`. `/usr/bin/env gh pr merge 1` gives a merge.
- `gh pr merge 1` gives a merge behind each of `env -u GH_TOKEN`, `command -p`, `time -p`, `/usr/bin/env`, `nice` and after `elif`.
- `command -v git push origin main`, `command -V gh pr merge 1` and `env -u git push origin main` give nothing.
- With `main` checked out and `main` as where a push goes, `env -C <folder> git push`, `env -C<folder> git push`, `env -iC <folder> git push`, `env --chdir <folder> git push` and `env --chdir=<folder> git push` give nothing (the spec's C2).

The risk is taking the wrong word for the program. An option that takes a value and is not listed leaves that value as the program, so the command goes unjudged. A listed option that does not take one hides the program after it.

`env -S`, a path to `time` with `-o` or `-f`, `stdbuf`, `ionice`, `bash -c`, an alias and a script stay unread (the spec's C3). Once the guard reads through `parts`, it judges these prefixes too, which the spec's C1 records as accepted. Other accepted work also changes `parts` and `src/asdlc/domain/shell.py`, so whoever merges second runs the tests of both.

## Done when

- With `task/x` checked out, each of the six push commands above gives a push and `/usr/bin/env gh pr merge 1` gives a merge, shown by tests in `tests/domain/test_merge.py` (R1).
- `gh pr merge 1` gives a merge behind `env -u GH_TOKEN`, `command -p`, `time -p`, `/usr/bin/env`, `nice` and `elif` (R2).
- `command -v git push origin main`, `command -V gh pr merge 1` and `env -u git push origin main` give nothing (R3).
- The five `env -C` and `--chdir` lines give nothing with `main` checked out.
- `tests/domain/test_shell.py` has the cases listed above for what `parts` gives.
- The tests already in `tests/domain/test_shell.py` and `tests/domain/test_merge.py` pass unchanged.
- `acts`, `refusal`, `programs` and `plugins/asdlc/hooks/hooks.json` are unchanged.
- `just check` exits 0.
