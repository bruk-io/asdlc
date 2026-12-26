---
kind: task
step: 2
delivers: [R1, R2, R4, R5]
depends: [01-tell-the-current-command]
size: 5
---
# Task: Refuse a push when the command is not the current one

## What to build

Step 2 of `intent/old-install-judges-push/plan.md`. Read that step, the spec's requirements and Design, and the plan's Risks before starting. It uses `command current`, which task `01-tell-the-current-command` adds to `plugins/asdlc/scripts/command`.

This is a 5 because the plan names it the riskiest step: a reader that returns too little lets an older command judge a push, and one that matches too much refuses ordinary commands in every session with no current install. It reads a command line and finds repositories in POSIX shell.

In `plugins/asdlc/scripts/run-gate`, before the lines that choose the command and call `asdlc hook run "$1"`, for both `merge` and `guard` and not for `write`:

1. Take the Bash command out of the input with `called()`, which is already in the script. It is defined below the point where the check goes, so move it up. When it fails, look at the whole input. For another tool it prints the tool's name, which holds no `git push`. Its output still holds the JSON escapes, so before the match turn `\"` into `"`, and `\n` and `\t` into spaces. A line continued with a backslash is still one command: join it, so that `git \`, a new line, then `push` is matched.
2. Look for `git` as a word, then its options, then `push` as a word. An option's argument may be quoted, as in `git -C "a folder" push`, and `-C`, `-c`, `--git-dir`, `--work-tree` and `--namespace` take one. So `git stash push` does not match, and `echo "git push"` does.
3. When it matches and `"${0%/*}/command" current` fails, ask of the call's `cwd`, and of each folder a `git -C` in the command names, whether it is in a repository that uses asdlc, one with `intent/` on its `origin/main` or `main`. Resolve a relative `-C` against `cwd`, several in one `git` call one after the other, and a leading `~/` against `$HOME`.
4. When any of them uses asdlc, write the reason on stderr and exit 2, without calling asdlc. The reason says that the push was refused because the installed `asdlc` command is not the current one of this plugin folder, and to start a new session with uv installed and the network up, or to push by hand in a terminal.

Otherwise the script goes on as it does today.

Move the loop over `origin/main` and `main` at the end of the script into a shell function that both this check and the fallback use. It lists with `git ls-tree --full-tree`, without which a push from a subfolder would get through. The fallback on `main` already lists that way, so it does not change.

Change the script's header comment to say that a push is refused until the folder's own command is installed. In `README.md`, say the same under Install, which now says that after a failed install the session uses an earlier one, and under Who may merge.

In `tests/test_gate.py`, `test_what_asdlc_answers_is_passed_on` and `test_the_gate_calls_the_command_that_is_chosen` send `git push` to a command that is not the folder's own. Give the first a marked folder of its own (`own_folder`), and the second `gh pr merge 5`.

## Done when

- Under `merge` and under `guard`, with only an earlier command that would allow the call, under `by/` or in `asdlc/venv`, a test shows that `git push` is refused and that stderr says the command is not the current one of this plugin folder and what to do.
- Under both, tests show the same refusal for `git -C <folder> push` from outside any repository, a push after a `cd` written on a new line, a push continued onto a second line with a backslash, and a push from a subfolder of the repository.
- A test shows that with a marked folder of its own, the push is passed to that command.
- A test shows that `gh pr merge 5`, `git stash push` and `ls`, with `git push` in the call's `description`, are passed to the earlier command.
- A test shows that with only an earlier command, a push in a repository that does not use asdlc is not refused.
- The header comment of `run-gate` and both places in `README.md` say that a push is refused until the folder's own command is installed.
- `just check` exits 0.
