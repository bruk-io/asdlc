---
kind: plan
---
# Plan: Session start deletes any week-old asdlc-* entry in TMPDIR

## Files that change

- plugins/asdlc/scripts/install
- tests/test_install.py
- docs/session-copies.md (new)

## Order of work

### Step 1: Make the session's copy without removing what asdlc did not make
- delivers: R1, R3

In `plugins/asdlc/scripts/install`, after the lock is taken:

- Remove the `find "$temp" -maxdepth 1 -name 'asdlc-*' -mtime +7` line, and the `rm -rf "$copy" "$copy.new"` line. Until step 3 is built, no start removes another session's copy.
- Build the copy in a folder made by `mktemp -d "$temp/asdlc-<session>.new.XXXXXX"`, where `<session>` is the session id, or `$$` when there is none, as today. Write the marker `.asdlc-copy` at its top before `venv` and `bin`.
- The marker is lines of text: the name `asdlc-<session>` (never the `.new.XXXXXX` name), one line for each process that uses the copy, and, only where `/proc/self/ns/pid` is there, the host name (`uname -n`) and the PID namespace (`readlink /proc/self/ns/pid`). A process line holds `CLAUDE_PID`, or says it is unknown when that is unset or not a number.
- Add a function that says whether a folder is a session copy, marked or unmarked, for this step and step 3 to use. Both are a folder, not a link, that the current user owns, with nothing at its top, hidden names included, but `.asdlc-copy`, `bin` and `venv`. A marked one's `.asdlc-copy` names the folder it is in, or names it but for a `.new.XXXXXX` ending on the folder's own name. An unmarked one has a `bin` holding only `asdlc`, a link to `../venv/bin/asdlc`, and has `venv/pyvenv.cfg`.
- Remove the entry at `$temp/asdlc-<session>` only when that function says it is a session copy, whether or not its process is running, and then `mv` the new folder there. When anything else is there, a link included, leave it and put the new folder on `PATH` where it is. Test for this before the `mv`: `mv` onto a folder moves the new one inside it.
- A new marker keeps the process lines of the marker it replaces, leaving out processes that have exited, by the test in step 3. Until step 3 is built it keeps them all. Replacing a copy with no marker that was made since the last restart adds one unknown process. Until step 3 can read the restart time, replacing any unmarked copy adds it.
- Say in the header comment what the marker is and what a start replaces.

Nothing added prints. `plugins/asdlc/hooks/model.ts` does not change.

Tests, in `tests/test_install.py`: make `install()` set or unset `CLAUDE_PID` itself, because `os.environ` holds one when the tests run under Claude Code. Use `restore` with a hand-made `venv`, as `test_after_clear_the_new_session_gets_a_copy_with_nothing_installed` does, where no install is needed.

### Step 2: Try what the design takes from Claude Code

Groundwork for step 3. It writes `docs/session-copies.md` (new), with what was tried, the commands that gave each answer, and what was not tried, with no local path, account detail or secret. Try, with a `SessionStart` hook that records `CLAUDE_PID`, its stdin's `source` and `session_id`, and the process that runs it:

- Whether `CLAUDE_PID` is set in the hook and is the `claude` process, on macOS and on Linux.
- The same in the desktop app, an IDE, and a background or cloud session, where one is to hand.
- What runs after `/clear`, `/resume` and a fork, and whether the process changes.
- Whether a session can move to another process with no `SessionStart` hook running, such as a background session that the supervisor stops or restarts (C2).

When an answer is not the one the spec's design assumes, stop with `asdlc task stop --message` and take it to the owner of C2. The spec is changed on `spec/session-prune-removes-only-own`, not on a task branch. The task for step 3 depends on this step's task, so it is not built before then. This is a dependency between tasks and not an open product question.

### Step 3: Remove the copies that no open session uses
- delivers: R2, R4, R5, R6

In `plugins/asdlc/scripts/install`, after the session's own copy is in place and still inside the lock, at startup, resume, fork and `restore`, look at each other `asdlc-*` entry in `$temp` and pass it to the function from step 1.

- A marked copy is removed when the host and namespace in its marker are this start's (both absent where there is no `/proc/self/ns/pid`), and either it was made before the last restart, or it has at least one process line and every one is a number of a process that is not running.
- A process is running when `kill -0` succeeds, `/proc/<pid>` is there, or `ps -p` finds it. `kill -0` alone also fails for another user's process. Where there is no `/proc` and `ps -p $$` fails, the script cannot tell, and counts the process as running.
- An unmarked copy is removed when it was made before the last restart.
- Everything else is left.

The restart time is `btime` in `/proc/stat`, read with `awk`, or else `sysctl -n kern.boottime`. Call `sysctl` with `/usr/sbin` added to the end of `PATH`, because `/usr/bin:/bin` does not hold it. "Made before the last restart" means `find "$folder" -maxdepth 0 -mmin +<minutes>` matches, where the minutes are the time since the restart rounded up, plus one, so that rounding keeps. When the time cannot be read, no copy counts as made before it.

A failure to remove prints nothing and does not fail the start. Finish the marker rules step 1 left: leave out exited processes, record those of a marker from another host or namespace as one unknown process, and add the unknown process only for an unmarked copy made since the restart. Rewrite the header comment to say what a start removes.

Tests, in `tests/test_install.py`, with copies built by hand: a process that has exited (`subprocess.Popen(["true"])` and `wait`), one that is running, process 1 for another user's, `os.utime` to a date in 2000 for a copy made before the restart, and stand-in `awk` and `sysctl` that fail for a time that cannot be read.

## Risks

- Step 3 is the riskiest: it runs `rm -rf` on folders in a shared temp folder, and a wrong answer takes `asdlc` off an open session's `PATH`. Every test of removal also checks what must be kept.
- C2: a session that moves to another process with no start hook can lose its copy, and so can one after a clock set forward, on a `TMPDIR` shared between macOS machines, or with two installs that do not share the lock. Step 2 tries only the first.
- C1 and C2: copies are kept after `/clear` or `/resume` until the process exits, and with a Claude Code older than 2.1.214 until a restart, so they still take up space.
- C3: a folder someone else built with the layout of an earlier copy is removed after a restart. Sessions still running an earlier version of the script still remove week-old `asdlc-*` entries.
- The first start after a restart may remove many copies while it holds the lock, and another start gives up after two minutes of waiting.
- `tasks/04-install-the-folders-commit` of `merged-changes-reach-installs` also rewrites `plugins/asdlc/scripts/install` and `tests/test_install.py`. It changes which environment is copied, not where the copy goes. Whichever is built second has to keep the other's behaviour, including its `hook run revoke` on every path that fails.
- CI runs on Linux and development is on macOS. `find -mmin`, `ps`, the restart time and the namespace differ between them, so `just check` on one does not prove the other.

## Proof

All tests are in `tests/test_install.py`, run by `just check` on macOS and in CI on Linux.

- R1: a start leaves an old `asdlc-scratch/` with a file, an old `asdlc-eval-*` folder, a symbolic link at `asdlc-<session>` and a user's folder there, each unchanged, for `startup` and `restore`. `hooks.json` runs the same script for resume and fork, which `test_the_install_runs_on_startup_resume_and_fork_and_not_on_clear_or_compact` already shows.
- R2: a copy whose marker names a running process, dated in 2000 but with the restart time unreadable, and one dated now, are both still there after another session's start.
- R3: with a user's folder or link at `asdlc-<session>`, the start exits 0 with nothing on stdout or stderr, the entry is unchanged, and the folder `env` puts on `PATH` holds a runnable `asdlc`.
- R4: a copy whose only process has exited is removed by the next start and by `restore`, one of two processes where one still runs is kept, and a second start for the same session under another `CLAUDE_PID` records both processes.
- R5: an unmarked copy in the earlier layout dated in 2000 is removed, and one dated now is kept.
- R6: a copy dated now with an unknown process, with no marker, or with a number in use (process 1) is kept, and so is one dated now whose marker names another host or namespace, or whose restart time cannot be read and records no process ID.
- C2, not a requirement: a person reads `docs/session-copies.md` and finds each case of step 2 answered or listed as not tried.
