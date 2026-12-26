---
kind: task
step: 3
delivers: [R2, R4, R5, R6]
depends: [01-make-the-copy-safely, 02-try-claude-code-behaviour]
size: 5
---
# Task: Remove the session copies that no open session uses

## What to build

Step 3 of `intent/session-prune-removes-only-own/plan.md`, all of it, in `plugins/asdlc/scripts/install`. It builds on the marker and the session-copy function of `01-make-the-copy-safely`, and on the answers in `docs/session-copies.md` from `02-try-claude-code-behaviour`.

After the session's own copy is in place and still inside the lock, at startup, resume, fork and `restore`, look at each other `asdlc-*` entry in `$temp` and pass it to that function.

- A marked copy is removed when the host and namespace in its marker are this start's (both absent where there is no `/proc/self/ns/pid`), and either it was made before the last restart, or it has at least one process line and every one is a number of a process that is not running.
- A process is running when `kill -0` succeeds, `/proc/<pid>` is there, or `ps -p` finds it. `kill -0` alone also fails for another user's process. Where there is no `/proc` and `ps -p $$` fails, the script cannot tell, and counts the process as running.
- An unmarked copy is removed when it was made before the last restart.
- Everything else is left.

The restart time is `btime` in `/proc/stat`, read with `awk`, or else `sysctl -n kern.boottime`. Call `sysctl` with `/usr/sbin` added to the end of `PATH`, because `/usr/bin:/bin` does not hold it. "Made before the last restart" means `find "$folder" -maxdepth 0 -mmin +<minutes>` matches, where the minutes are the time since the restart rounded up, plus one, so that rounding keeps. When the time cannot be read, no copy counts as made before it.

A failure to remove prints nothing and does not fail the start. Finish the marker rules: a new marker leaves out processes that have exited, and replacing an unmarked copy adds the unknown process only when it was made since the restart. Rewrite the header comment to say what a start removes.

It is a 5 because it runs `rm -rf` on folders in a shared temp folder, where a wrong answer takes `asdlc` off an open session's `PATH`, and `find`, `ps`, the restart time and the namespace differ between macOS and Linux. It is not split: marked and unmarked copies are judged in one pass by the same restart time, and the marker rules left over need that time and the running-process test.

Tests go in `tests/test_install.py`, with copies built by hand: a process that has exited (`subprocess.Popen(["true"])` and `wait`), one that is running, process 1 for another user's, `os.utime` to a date in 2000 for a copy made before the restart, and stand-in `awk` and `sysctl` that fail for a time that cannot be read. Every test of removal also checks what must be kept.

`tasks/04-install-the-folders-commit` of the intent `merged-changes-reach-installs` also rewrites this script and its tests. Whichever is built second keeps the other's behaviour, including its `hook run revoke` on every path that fails.

## Done when

- A test shows that a copy whose marker names a running process is still there after another session's start, both when it is dated in 2000 and the restart time cannot be read, and when it is dated now.
- A test shows that a copy whose only process has exited is removed by the next start and by `restore`, and that one with two processes, one still running, is kept.
- A test shows that an unmarked copy in the earlier layout dated in 2000 is removed, and one dated now is kept.
- A test shows that a copy dated now is kept when it records an unknown process, has no marker, names a number in use (process 1), or names another host or namespace.
- A test shows that a copy that records no process ID is kept when the restart time cannot be read.
- A test shows that a new marker leaves out a process that has exited.
- A copy that cannot be removed leaves the start exiting 0 with nothing on stdout or stderr, and a test shows it.
- The header comment says what a start removes.
- `just check` passes on macOS and in CI on Linux.
