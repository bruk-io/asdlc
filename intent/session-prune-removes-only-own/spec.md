---
kind: spec
---
# Spec: Session start deletes any week-old asdlc-* entry in TMPDIR

## Requirements

### R1: Starting a session never removes a file or folder in `TMPDIR` that asdlc did not make

This holds whatever its name and age, including one at the path where the session's copy would go. It holds at startup, resume, fork and after `/clear`. A symbolic link there that asdlc did not make is not removed either.

### R2: Starting a session does not remove the copy that another open session is using

This holds however long that session has been open.

### R3: A session gets its own copy, first on its `PATH`, when its usual path holds something asdlc did not make

The script still prints nothing.

### R4: A session start removes the session copies whose sessions have ended

A session copy is a folder that a session start made in `TMPDIR` to hold a session's `asdlc`. Here a session has ended when the Claude Code process that ran its start has exited. The next start, or the restore after `/clear`, removes a copy once that is so for every session that used it. This holds whatever the copy's age. R6 covers the cases where the script cannot tell.

### R5: A copy made by an earlier version is removed by the first session start after the machine has restarted

Such a copy holds no marker, so nothing says which process used it. No process lives through a restart, so no open session can be using a copy made before the last one and not made again since. Until then the copy is kept.

### R6: A session start keeps a copy when it cannot tell that no open session uses it

This holds at least in these cases:

- The copy was made since the last restart, or the time of that restart cannot be read, and it records no process ID, or a recorded ID is in use, even by another program. A copy with no marker records none.
- The copy was made under another host name or PID namespace.

## Design

All of it is in `plugins/asdlc/scripts/install`, with tests in `tests/test_install.py`.

### Telling that a session is open

The script uses `CLAUDE_PID`. The [environment variable reference](https://code.claude.com/docs/en/env-vars) says Claude Code sets it to its own process ID in hook commands, from version 2.1.214. A `SessionStart` hook also gets `session_id` and `source` on stdin ([hooks reference](https://code.claude.com/docs/en/hooks)), and neither says which other sessions are open. So each copy records the process that uses it, and a later start asks whether that process is still there.

What was checked: in a Bash tool command, `CLAUDE_PID` named a running `claude` process. What was not tried: reading it in a `SessionStart` hook; its value on Linux, in the desktop app, an IDE, a background or cloud session; and whether a session can move to another process without a `SessionStart` hook running. If it can, R2 fails for that session, so the build has to try the cases it can.

The [agent view reference](https://code.claude.com/docs/en/agent-view) says one such move happens: a supervisor stops the process of a background session left unattached for an hour or more, or restarts it after an update, and the session resumes in a new process. It does not say whether a `SessionStart` hook runs then, and this was not tried (C2).

### The marker

Each copy gets a file, `.asdlc-copy`, at its top. It records the name of the session's folder, `asdlc-<session>`, even while the copy is still being built under another name, one line for each process that uses the copy, and on Linux the host name (`uname -n`) and PID namespace (`/proc/self/ns/pid`). macOS records neither: its `TMPDIR` is taken to be local to the machine.

- When `CLAUDE_PID` is unset or not a number, the process is recorded as unknown.
- When a start replaces a copy for the same session, the new marker keeps the old marker's process lines, leaving out processes that have exited. Two processes that share a session id are then both recorded. Replacing a copy with no marker, made since the last restart, records one unknown process.

### What a start removes

The `find` line that removes `asdlc-*` entries more than a week old goes. After making its own copy, and inside the lock the script already takes, a start looks at each other `asdlc-*` entry in `TMPDIR`. It considers one only when it is a folder, not a link, that the current user owns, holding nothing at its top but `.asdlc-copy`, `bin` and `venv`.

- A marked copy is one whose `.asdlc-copy` names the folder it is in, or names it but for a `.new.XXXXXX` ending on the folder's own name. It is removed when the host and namespace recorded are this start's, and either it was made before the last restart, or every process line is a number of a process that is not running. A process counts as running when `kill -0` succeeds, `/proc/<pid>` is there, or `ps -p` finds it. `kill -0` alone is not enough: it also fails for a process another user owns.
- An unmarked copy is one of earlier versions' layout: `bin` holds only `asdlc`, a link to `../venv/bin/asdlc`, and `venv/pyvenv.cfg` is there. It is removed when it was made before the last restart.
- Everything else is left.

"Made before the last restart" means the folder's modification time is older than the machine's uptime (`find -mmin`), rounded towards keeping. The restart time is `btime` in `/proc/stat` on Linux and `sysctl -n kern.boottime` on macOS. A failure to remove prints nothing and does not fail the start.

This runs at startup, resume, fork and after `/clear`. It does not use `SessionEnd`: that hook's time budget is 1.5 seconds by default, a plugin's `timeout` does not raise it, and a session that is killed may never run it.

### Making this session's copy

- A new copy is built in a folder that `mktemp -d` makes, named `asdlc-<session>.new.XXXXXX`, with the marker written first. Nothing has to be removed to make room, and a half-built folder left by a killed start is removed like any other marked copy.
- The entry at `asdlc-<session>` is replaced only when it is a marked or unmarked copy as above, whether or not its process is running.
- When something else is there, it is left alone, and the folder just built stays where it is and is the copy that goes on `PATH` (R3). The `/asdlc` pane looks for the copy at `asdlc-<session>` (`candidates` in `plugins/asdlc/hooks/model.ts`), does not run what is not asdlc, and goes on to `asdlc` on `PATH`. If that entry holds a runnable `bin/asdlc` of the user's own, the pane runs it, as it would today after a failed start.

The accepted spec `merged-changes-reach-installs` also changes this script: which environment the copy is made from. It does not change where the copy goes or what is removed from `TMPDIR`. It does remove unused folders under the plugin's data folder, which this spec does not cover.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Each session still gets its own copy of `asdlc`, first on its `PATH`. | As today, at `asdlc-<session>`. R3 covers a path that is taken. |
| The script prints nothing when it works. | Nothing added prints. A taken path (R3) and a copy that cannot be removed are not failures and print nothing either. |

## Open questions from intent

### Q1: Should copies that ended sessions left behind still be removed, and after how long?
- answer: answered

Yes, by the owner's decision (C1). They are removed by the first session start after the session's process has exited, with no waiting period (R4).

### Q2: How can the script tell that a session is still open?
- answer: answered

By the process ID Claude Code gives the hook, recorded in the copy (Design, C2). Not tried in a `SessionStart` hook.

### Q3: What should happen to copies already in `TMPDIR` that earlier versions of the script made?
- answer: answered

Each is removed by the first session start after the machine has restarted, and kept until then (R5, C3).

## Areas of concern

### C1: Copies that ended sessions left behind take up space
- owner: Bruk Habtu

Each session leaves a whole environment in `TMPDIR`. How much space that takes was not measured.

Decided 2026-12-25 by the owner: clean up old copies unless we need them. This spec reads a copy as needed while an open session is using it, the intent's second outcome. The decision replaces an agent's decision of the same day, to remove no left behind copy, which the draft proposed.

### C2: Telling that a session is open rests on its process
- owner: Bruk Habtu

The owner's decision (C1) needs a way to tell. The one designed here is an agent's choice, open to the owner in review. It errs towards keeping:

- After `/clear` or a switch with `/resume`, the old session's copy is kept until the process exits, though that session is no longer open. Its background commands may still have the copy on `PATH`, which was not tried.
- A process ID that another program has taken over keeps a copy until the machine restarts.
- With a Claude Code older than 2.1.214, copies are removed only after a restart.

A background session whose process the supervisor has stopped counts as ended (R4), though it can be resumed. A start elsewhere then removes its copy, which it gets again only if its resume runs a `SessionStart` hook. Background commands that Claude Code carries over to the next process may have the copy on `PATH` in the meantime.

It can still remove a copy in use in these cases, none tried: a session that moves to another process without a start hook, as a restarted background session would if no hook runs; a clock set forward after a copy was made, which can make the copy look older than the restart; a `TMPDIR` shared between machines on macOS; and two plugin installs with separate data folders, which do not share the lock, where one removes a dead copy while the other is replacing it. Not taken: removing copies by age, which can remove an open session's copy.

### C3: Copies made by earlier versions are known only by their layout
- owner: Bruk Habtu

Removing them after a restart follows the owner's decision (C1) as far as the script can tell what is needed. On a machine that is not restarted they stay. A folder someone else built with that exact layout under an `asdlc-*` name would be removed, against R1; it is taken as too unlikely to guard against. Half-built folders that earlier versions left (`asdlc-<session>.new`) match only if they were built as far as the link, and are otherwise left. A session still running an earlier version of the plugin still removes week-old `asdlc-*` entries as before.

Eval folders (`asdlc-eval-*`, `new_folder` in `src/asdlc/io/evals.py`) are not session copies. Where `TMPDIR` is `/tmp`, the week-old line removes them today, and after this change a session start does not.
