# What session copies take from Claude Code

`plugins/asdlc/scripts/install` will record `CLAUDE_PID` in each session copy, and remove a copy once no process it records is running. This page records what was tried of that. It is groundwork for `intent/session-prune-removes-only-own`.

Tried on 2026-12-25 with Claude Code 2.1.358, on macOS 27.0.1 (arm64), from a terminal. No answer contradicts the spec's design. What was not tried is listed at the end.

## Answers

- In a `SessionStart` hook, `CLAUDE_PID` was set, and was the process ID of the `claude` process that ran the hook. It was the hook shell's parent in every run, for a hook in project settings and for a plugin hook.
- In a background session it is the session's own worker process, not the supervisor (`claude daemon run`).
- Startup, resume, fork and `/clear` each ran `SessionStart`. `/clear`, `/resume` and `/branch` inside a session kept the process. Resume and fork from the command line are new processes.
- Every time a session was seen to get a new process, `SessionStart` ran in that process.
- A process can end with no `SessionEnd` hook: a killed worker, and a background session that the supervisor ended, whether left idle or with nothing typed. The design does not use `SessionEnd`.

## The probe

A new folder under `/tmp` for the trials, called `$probe` here. Its `.claude/settings.json` ran one script on both events:

```json
{"hooks": {
  "SessionStart": [{"hooks": [{"type": "command", "command": "sh \"$CLAUDE_PROJECT_DIR/probe.sh\""}]}],
  "SessionEnd": [{"hooks": [{"type": "command", "command": "sh \"$CLAUDE_PROJECT_DIR/probe.sh\""}]}]
}}
```

`probe.sh` wrote to a log the event, `source` or `reason` and `session_id` from stdin, then `CLAUDE_PID`, its own `$PPID`, and `ps -o pid=,ppid=,command=` for each process above it.

The trials were started from inside another Claude Code session, which has its own `CLAUDE_PID`. So each `claude` below ran with an emptied environment, and a value the hook saw could not have been inherited. `$claude` is the path of the `claude` program, and `claude` stands for:

```sh
env -i HOME="$HOME" USER="$USER" PATH=/usr/bin:/bin:/usr/sbin:/sbin \
  SHELL=/bin/zsh TERM=xterm-256color LANG=en_US.UTF-8 "$claude"
```

`$flags` stands for `--model haiku --setting-sources project --strict-mcp-config --tools ""`. Interactive commands ran in a `tmux` server made for the trial. Process IDs are written P1, P2 and so on, one letter and number for each process.

## macOS, in a terminal

| Command | `SessionStart` `source` | Process | Session id |
|---|---|---|---|
| `claude -p 'Reply with: ok' --max-budget-usd 0.05 $flags` | `startup` | P1 | A |
| `claude $flags` | `startup` | P2 | B |
| `/resume A`, inside P2 | `resume` | P2, same | A |
| `/branch`, inside P2 | `fork` | P2, same | C, new |
| `/clear`, inside P2 | `clear` | P2, same | D, new |
| `claude --resume A $flags` | `resume` | P3, new | A |
| `claude --resume A --fork-session $flags` | `fork` | P4, new | E, new |
| `claude --continue $flags` | `resume` | P5, new | D |
| `claude --plugin-dir ./plug $flags`, with a `SessionStart` hook in the plugin | `startup` | P6 | F |

`CLAUDE_PID` equalled the hook's `$PPID` in every row. For P1, started with `&`, it also equalled `$!`. Inside P2, each change ran `SessionEnd` for the old session id (`reason` `resume`, `resume` and `clear`) and then `SessionStart` for the new one.

## Moving between processes (C2)

### To the background

| What was done | What ran |
|---|---|
| `/background` inside an interactive session A | `SessionStart`, `source` `fork`, in a new worker under a new session id, and then `SessionEnd` in the old process, `reason` `prompt_input_exit` |
| The left arrow in an interactive session with nothing typed, which opens the agent view | `SessionStart`, `source` `startup`, in a new worker under a new session id. The first process kept running. A third `SessionStart` ran in one more worker that `claude agents` did not list |
| Ctrl+C twice, to leave that agent view | `SessionEnd` in the first process and in the unlisted worker. The moved session's worker was gone with no `SessionEnd`, and `claude agents` no longer listed it |

### A background session

`G` was started with `claude --bg 'Reply with: ok' $flags`. The hook ran with `source` `startup` in the worker, whose command showed as `claude bg-spare`. A worker that resumed a stopped or idle session showed as `claude --resume <transcript>`. `claude --bg $flags`, with no prompt, ran it too. The prompt goes before `--tools`.

| Command | What ran | Process |
|---|---|---|
| `claude respawn G`, while its process ran | `SessionEnd` (`other`), then `SessionStart` `resume` | new |
| `claude stop G` | `SessionEnd` (`other`) | ended. `claude agents --json --all` still listed G, with no `pid` |
| `claude respawn G`, after the stop | `SessionStart` `resume` | new |
| `claude stop G`, then `claude attach G` | `SessionStart` `resume` | new |
| `kill -9` on G's worker | nothing in the 45 seconds watched: no hook, and the supervisor did not start it again. A later `claude respawn G` ran `SessionStart` `resume` | ended, then new |

The session id stayed G in every row. `CLAUDE_PID` named the new worker each time.

### Left idle

G was left with nothing attached and nothing sent to it, after a `claude respawn G`. The supervisor ended its process 61 minutes later, with no `SessionEnd` hook. Its log, `~/.claude/daemon.log`, said:

```
[bg] bg retire 6e1353dd: settled, idle 61m
```

`6e1353dd` is G. `claude agents --json --all` still listed it, with no `pid`. `claude attach G` then ran `SessionStart` with `source` `resume`, in a new process, under the same session id.

So the case the spec names in C2, a session the supervisor stops and resumes later, runs `SessionStart` when it resumes. Until then it has no process, and counts as ended (R4).

## Not tried

- Linux, in every case above. So the value of `CLAUDE_PID` on Linux is not known.
- The desktop app.
- An IDE: neither the VS Code extension nor a JetBrains one.
- A cloud session.
- The Agent SDK.
- The supervisor restarting a session after a Claude Code update. `claude respawn` is the nearest thing tried.
- Background commands: whether one outlives its session's process, or is carried to the next, and what `PATH` it has. The trials gave the sessions no tools.
- The `/resume` picker, and `/resume` or `/clear` inside a background session.
- `/compact` and `/fork`.
- Any Claude Code version but 2.1.358, those older than 2.1.214 included.
