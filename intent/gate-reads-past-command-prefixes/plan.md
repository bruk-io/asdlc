---
kind: plan
---
# Plan: The merge gate misses a push or merge behind a prefix with an option, a path to env, nice or elif

## Files that change

- src/asdlc/domain/shell.py
- tests/domain/test_shell.py
- tests/domain/test_merge.py

## Order of work

### Step 1: Read past the options of a prefix, a path to env or nice, and elif
- delivers: R1, R2, R3

All of the change is to what `_unwrapped` drops, in `src/asdlc/domain/shell.py`. `parts` calls it on each command before `acts` in `src/asdlc/domain/merge.py` takes the first word for the program.

- Add `elif` to `_BEFORE`.
- Take `command` and `env` out of `_BEFORE`, and `time` out of `_BEFORE_TOO`. Read them, and `nice`, as the entries of `_WRAPPERS` are read: the prefix and its options are dropped, and none has a word of its own before the command it runs. `-u` and `--unset` of `env`, and `-n` and `--adjustment` of `nice`, take the word after them. So does a group of short options of `env` whose first `u` is its last letter, such as `-iu`; in `-uFOOu` the name is joined to the option. Assignments after the options of `env` are dropped as they are today.
- `env` and `nice` are also known by the last part of a path, so `/usr/bin/env` and `/usr/bin/nice` are read as they are. `command` and `time` are matched by the whole word only.
- `env` with `-C` or `--chdir` drops `env` alone and stops there, so the option is taken for the program and nothing after it is judged, as today. This covers `-C` written alone, joined to its folder (`-C<folder>`) or in a group (`-iC`), and `--chdir` and `--chdir=<folder>`. A `C` after a `u` in a group is part of the name that `-u` unsets, not this option.
- `command` with `v` or `V` among its options, alone or in a group such as `-pv`, drops `command` alone and stops there in the same way.

`acts`, `refusal`, `programs` and `plugins/asdlc/hooks/hooks.json` do not change.

Tests in `tests/domain/test_shell.py`, on the words `parts` gives:

- `git push` behind each of `env -u GH_TOKEN`, `env --unset GH_TOKEN`, `env -iu GH_TOKEN`, `env -i`, `command -p`, `time -p`, `/usr/bin/env`, `nice`, `nice -n 5`, `nice --adjustment 5` and `/usr/bin/nice` gives a command whose words start at `git`.
- `if false; then :; elif git push; then :; fi` gives a command whose words are `git push`.
- `command -v git push` and `command -V gh pr merge 1` give no command that starts with `git` or `gh`.

Tests in `tests/domain/test_merge.py`:

- With `task/x` checked out, each of the intent's seven commands gives its act: a push for `env -u GH_TOKEN git push origin main`, `command -p git push origin main`, `time -p git push origin main`, `/usr/bin/env git push origin main`, `nice git push origin main` and `if false; then :; elif git push origin main; then :; fi`, and a merge for `/usr/bin/env gh pr merge 1`.
- `gh pr merge 1` gives a merge behind each of `env -u GH_TOKEN`, `command -p`, `time -p`, `/usr/bin/env`, `nice` and after `elif`.
- `command -v git push origin main`, `command -V gh pr merge 1` and `env -u git push origin main` give nothing.
- With `main` checked out and `main` as where a push goes, `env -C <folder> git push`, `env -C<folder> git push`, `env -iC <folder> git push`, `env --chdir <folder> git push` and `env --chdir=<folder> git push` give nothing (the spec's C2).

## Risks

- There is one step, and its risk is taking the wrong word for the program. An option that takes a value and is not listed leaves that value as the program, so the command goes unjudged. A listed option that does not take one hides the program after it. The tests of R3 and the tests already in `tests/domain/test_shell.py` and `tests/domain/test_merge.py` hold the other direction, and pass unchanged.
- The guard reads through `parts` once the work of other accepted specs is built, and then judges these prefixes too (C1). `push-behind-shell-syntax-seen` is being built in the same file. Its task `01-second-push-reading` reads commands as `parts` does, so whichever of the two merges second runs the tests of both.
- The accepted spec of `gate-reads-backtick-commands` also changes `parts`, in the same file, so the two can conflict when merged.
- `env -C` and `--chdir` stay unread (C2), and so do `env -S`, a path to `time` with `-o` or `-f`, `stdbuf`, `ionice`, `bash -c`, an alias and a script (C3).

## Proof

- R1: `tests/domain/test_merge.py`, each of the intent's seven commands gives its act. That a call with an act and no grant is refused is `test_why_a_call_is_refused` in the same file, which does not change.
- R2: `tests/domain/test_merge.py`, `gh pr merge 1` behind each prefix gives a merge.
- R3: `tests/domain/test_merge.py`, the three commands give nothing.
- All of them: `just check` exits 0.
