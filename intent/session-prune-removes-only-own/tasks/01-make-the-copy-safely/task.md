---
kind: task
step: 1
delivers: [R1, R3]
size: 3
---
# Task: Make the session's copy without removing what asdlc did not make

## What to build

Step 1 of `intent/session-prune-removes-only-own/plan.md`, all of it. Today `plugins/asdlc/scripts/install` removes every `asdlc-*` entry in `$temp` more than a week old (`find ... -mtime +7`), then removes whatever is at `$copy` and `$copy.new` (`rm -rf "$copy" "$copy.new"`), whether or not asdlc made it.

In that script, after the lock is taken:

- Remove both of those lines. Until the task for step 3 is built, no start removes another session's copy.
- Build the copy in a folder made by `mktemp -d "$temp/asdlc-<session>.new.XXXXXX"`, where `<session>` is the session id, or `$$` when there is none, as today. Write the marker `.asdlc-copy` at its top before `venv` and `bin`.
- The marker is lines of text: the name `asdlc-<session>` (never the `.new.XXXXXX` name), one line for each process that uses the copy, and, only where `/proc/self/ns/pid` is there, the host name (`uname -n`) and the PID namespace (`readlink /proc/self/ns/pid`). A process line holds `CLAUDE_PID`, or says it is unknown when that is unset or not a number.
- Add a function that says whether a folder is a session copy, marked or unmarked. This task uses it, and so does the task for step 3. Both kinds are a folder, not a link, that the current user owns, with nothing at its top, hidden names included, but `.asdlc-copy`, `bin` and `venv`. A marked one's `.asdlc-copy` names the folder it is in, or names it but for a `.new.XXXXXX` ending on the folder's own name. An unmarked one has a `bin` holding only `asdlc`, a link to `../venv/bin/asdlc`, and has `venv/pyvenv.cfg`.
- Remove the entry at `$temp/asdlc-<session>` only when that function says it is a session copy, whether or not its process is running, and then `mv` the new folder there. When anything else is there, a link included, leave it and put the new folder on `PATH` where it is. Test for this before the `mv`: `mv` onto a folder moves the new one inside it.
- A new marker keeps all the process lines of the marker it replaces. Leaving out exited processes comes with step 3, which has the test for a running process. Replacing an unmarked copy adds one unknown process, because this task cannot read the restart time.
- Say in the header comment what the marker is and what a start replaces.

Nothing added prints. `plugins/asdlc/hooks/model.ts` does not change.

Tests go in `tests/test_install.py`. Make its `install()` set or unset `CLAUDE_PID` itself, because `os.environ` holds one when the tests run under Claude Code. Where no install is needed, use `restore` with a hand-made `venv`, as `test_after_clear_the_new_session_gets_a_copy_with_nothing_installed` does.

`tasks/04-install-the-folders-commit` of the intent `merged-changes-reach-installs` also rewrites this script and its tests. Whichever is built second keeps the other's behaviour, including its `hook run revoke` on every path that fails.

## Done when

- The script no longer holds the `-mtime +7` line or the `rm -rf "$copy" "$copy.new"` line.
- A test shows that a start leaves an old `asdlc-scratch/` holding a file, an old `asdlc-eval-*` folder, a symbolic link at `asdlc-<session>` and a user's folder there, each unchanged, for `startup` and for `restore`.
- A test shows that with a user's folder or link at `asdlc-<session>`, the start exits 0 with nothing on stdout or stderr, and the folder the env file puts on `PATH` holds a runnable `asdlc`.
- A test shows that a new copy has `.asdlc-copy` naming `asdlc-<session>` with the `CLAUDE_PID` given, or an unknown process when none is given.
- A test shows that a second start for the same session under another `CLAUDE_PID` records both processes.
- A test shows that an earlier, unmarked copy at `asdlc-<session>` is replaced and the new marker records an unknown process.
- `just check` passes.
