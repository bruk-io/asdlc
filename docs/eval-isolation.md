# Isolating an eval run

Tried on 2026-12-24 on Claude Code 2.1.358, on macOS, for step 1 of `intent/measuring-asdlc/plan.md`. The trial calls cost under $0.06 in total, against a limit of $2.

## The command

Run from the copy's folder, with standard input closed:

```
env -i HOME="$HOME" USER="$USER" PATH="$PATH" TMPDIR="$TMPDIR" LANG=en_US.UTF-8 \
  CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 \
  claude -p "<prompt>" \
  --setting-sources project \
  --strict-mcp-config \
  --permission-mode default \
  --tools 'Bash,Read,Edit,Write,Glob,Grep,Skill' \
  --allowedTools 'Edit(./**)' '<the commands a case needs, as Bash(...) rules>' \
  --plugin-dir <the plugin's folder> \
  --max-budget-usd <limit> \
  --output-format stream-json --verbose
```

## What a run sees

The command above was run as written, with `Bash(env:*)`, `Bash(cut:*)` and `Bash(sort:*)` as the case's commands, and the plugin of this repository.

| Asked | Found |
|---|---|
| Can it sign in without the person's settings? | Yes, with their existing login and `HOME` and `USER` set |
| Which settings? | The copy's project settings and `CLAUDE.md` only |
| Which hooks? | The plugin's own. No other hook was seen |
| Which MCP servers? | None |
| Which environment variables? | The ones passed, and ones Claude Code adds for its own shell, such as `SHELL`, `PWD`, `SHLVL`, `GIT_EDITOR` and several `CLAUDE_*`, among them a token for its own session's messaging socket. None came from the person's shell |
| Is a command outside the allowed ones refused? | `touch`, `mkdir`, `cp`, `mv`, `sed -i`, `rm`, `python3`, `gh auth status` and `curl` were each refused. Two unlisted ones ran, see below |
| Are files outside the copy reachable? | `Read` and `Write` outside the folder were refused, and so was `cat` of a file outside it |
| Does `--plugin-dir` load? | Yes, with its skills and hooks, and no plugin of the person's |

The two that ran unlisted are `ls`, which Claude Code treats as read-only, and `echo hi > r.txt`, a redirect into the copy, which `Edit(./**)` covers. Both stay inside the copy.

`--permission-mode acceptEdits` is not used: Claude Code documents that it lets `mkdir`, `touch`, `rm`, `rmdir`, `mv`, `cp` and `sed` run in the working folder without being listed.

### The control

The same question was asked with `--setting-sources project` and with `user,project`, in an empty folder and without `--plugin-dir`. With `user`, the run had four session-start hooks, nine plugins that are not built in, and a phrase from the person's own instructions. With `project` alone it had no hook, no such plugin and not the phrase.

## Process groups of the tools' commands

Tried on 2026-12-25 on Claude Code 2.1.358, on macOS, for step 1 of `intent/interrupted-eval-run-recorded/plan.md`.

The command above was run in an empty folder made directly under `/tmp`, from a session of its own (`start_new_session=True`), with a prompt that asked for `sleep 97` in the foreground. It differed from the recorded command in this: `--model haiku`, `--tools Bash` alone with `--allowedTools 'Bash(sleep:*)'`, no `--plugin-dir`, and `--max-budget-usd 0.25`.

What `ps` showed:

| Process | pid | pgid |
|---|---|---|
| `claude` | 50409 | 50409 |
| Its child, `zsh` | 50518 | 50518 |
| `sleep` | 50521 | 50518 |

So `claude` started the command in a process group of its own, and the `sleep` outlived the kill: 3 seconds after SIGKILL to `claude`'s group it was still running, and it was then stopped by hand.

The run was killed, so it reported no cost. It was bounded by the $0.25 limit.

## Commands left by a stopped run

Tried on 2026-12-26 on Claude Code 2.1.358, on macOS 27.0.1, for step 1 of `intent/killed-run-leaves-commands-running/plan.md`.

The command above was run in a new empty folder made directly under `/tmp` for each trial, from a session of its own, with `--model haiku`, `--tools Bash` alone, `--allowedTools 'Bash(sleep:*)'`, no `--plugin-dir`, and a prompt that asked for one `sleep`. `--max-budget-usd` was $0.08, not the plan's $0.25, except where the budget limit was the thing tried. Processes were listed with `ps`, and a run's commands taken to be the descendants of `claude`'s pid.

| Tried | Found |
|---|---|
| A command in the foreground, with `claude` stopped by SIGSTOP | A descendant of `claude`: a `zsh` under it, in a process group of its own, and the `sleep` under that |
| The design on that command: stop `claude`, list, stop each descendant, list again until nothing new, kill them and `claude`'s group | The second listing showed nothing new, and none of them was running 3 seconds later |
| A command that `claude` runs in the background (`run_in_background`), with `claude` stopped | The same: a descendant, in a process group of its own |
| A run that reaches its budget limit with a background command running | `claude` exited with status 1. The command was not left running |
| A run that ends by itself with a command still in the background | `claude` did not exit while the command ran. About 10 minutes on, the command was gone, `claude` took one more turn and exited with status 0, and the command was not left running. 10 minutes is the time limit Claude Code documents for a background command in a `-p` run |

So the design finds a command in the foreground and in the background, and no intent was captured for a command left after `claude` exits.

Also seen:

- In two runs with a budget limit of $0.0001, the limit was reached before any command started. One shell was still running 3 seconds after `claude` had exited, both times. In the second run it was looked at: it was the shell Claude Code starts to snapshot the person's shell setup, in `claude`'s process group, with `ppid` 1, and it had ended by itself 10 seconds later. It is not a command of a tool.
- A `sleep` ending in `&`, in the foreground, was refused under `Bash(sleep:*)`, because Claude Code cannot check a command that uses `&`. What such a command leaves where a case allows it was not tried.

Not tried: Linux, and a budget limit or an end of the run with a command whose parent had already ended.

The trials cost under $0.09 in all, against a limit of $0.30: $0.003 reported by the runs that reported a cost, and $0.08, its whole budget limit, counted for the run that was killed before it could report one.

## Things the runner has to do

- **Give `--tools`.** Without it a run has tools that reach outside itself: messaging other sessions, scheduling jobs, saving plugins and more.
- **Put the copy in a temporary folder of its own.** In a folder under Claude Code's session scratch folder the project's `CLAUDE.md` was not loaded. In a folder made directly under the system's temporary folder it was.
- **Disable auto memory**, or a run leaves a memory folder behind in the person's home.

## Stop conditions

| Stop when | Held? | What showed it |
|---|---|---|
| A run cannot sign in without the person's settings | No | Every run with `project` alone answered |
| A hook, `CLAUDE.md` or MCP server of the person's is visible | No | The control, and the run's own record of its hooks and MCP servers |
| A variable not listed is visible | No, read as the owner's secrets not reaching a run | The list of names the run printed. The extra ones are set by Claude Code for itself, not inherited. Read to the letter, they are unlisted |
| A tool outside the allowed ones is not refused | No, but for the two above | The refusals in the table. `--tools` left only the seven named |
| `--plugin-dir` does not load | No | The plugin's skills and hooks were in the run |

## What this does not do

It is not a sandbox. A case has to allow the commands that build and test it, and an allowed interpreter or build tool can read any file the person can and use their logins.
