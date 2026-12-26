---
kind: task
step: 2
delivers: []
size: 5
---
# Task: Try what the design takes from Claude Code and record the answers

## What to build

Step 2 of `intent/session-prune-removes-only-own/plan.md`: try what the spec's design takes from Claude Code, and write the answers in `docs/session-copies.md` (new). It is groundwork for step 3 and delivers no requirement. Read "Telling that a session is open" and C2 in `intent/session-prune-removes-only-own/spec.md` first.

The design has each session copy record `CLAUDE_PID`, so that a later start can ask whether that process still runs. Try, with a `SessionStart` hook that records `CLAUDE_PID`, its stdin's `source` and `session_id`, and the process that runs it:

- Whether `CLAUDE_PID` is set in the hook and is the `claude` process, on macOS and on Linux.
- The same in the desktop app, an IDE, and a background or cloud session, where one is to hand.
- What runs after `/clear`, `/resume` and a fork, and whether the process changes.
- Whether a session can move to another process with no `SessionStart` hook running, such as a background session that the supervisor stops or restarts (C2).

It is a 5 because every answer rests on Claude Code, outside this repository, and none is known before it is tried. It is not split: the trials use one probe hook and write one file.

The probe hook is for the trials and is not committed to the plugin. When an answer is not the one the spec's design assumes, stop with `asdlc task stop --message` and take it to the owner of C2. The spec is changed on `spec/session-prune-removes-only-own`, not on this task's branch.

## Done when

- `docs/session-copies.md` answers each of the four cases above, or lists it as not tried, the surfaces in the second one each by name.
- Each answer comes with the commands that gave it.
- The file holds no local path, account detail or secret.
- No answer in the file contradicts the spec's design, unless the owner of C2 has decided on it and the spec on `main` says so.
