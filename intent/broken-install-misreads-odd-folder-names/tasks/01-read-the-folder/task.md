---
kind: task
step: 1
delivers: [R1, R2]
size: 5
---
# Task: Read the call's folder in run-gate as the JSON means it

## What to build

Step 1 of `intent/broken-install-misreads-odd-folder-names/plan.md`, for R1 and R2 of the spec beside it.

`plugins/asdlc/scripts/run-gate` takes `cwd` out of the hook's input with the same `sed` line in two places: in `refuse_a_push`, and near the end of the script, where a broken install's merge or push is judged. `sed` copies the value as the JSON writes it and stops at the first quote, so `git -C` cannot enter an odd folder and the call is let through. Add one shell function and use it in both places.

The function runs POSIX `awk` with `LC_ALL=C` over `$input`, and needs no `jq` and no Python:

- It reads strings as `called` and `written` do, cutting the input at its quotes and counting the backslashes before each, and tracks the depth of brackets. Only a `cwd` key at the top of the input counts, never one inside `tool_input` or inside a string. When there are several, the last wins.
- It decodes every JSON escape of the value: `\"`, `\\`, `\/`, `\b`, `\f`, `\n`, `\r`, `\t` and `\uXXXX`, a surrogate pair included, writing a `\u` escape out as its UTF-8 bytes. It decodes in one pass from left to right, so that the second half of `\\` never starts another escape.
- An input that does not read as a whole (cut off, or with brackets that do not match) still gives the folder when its `cwd` was read before the fault. It does not exit with nothing the way `called` does.
- A newline at the end of the name is kept. `$(...)` drops it, so the function prints the value followed by a `.`, and the caller takes that one character off with `${cwd%.}`.
- With no `cwd` to give, the caller looks in `.`, as now.

In `refuse_a_push`, the list of folders is read one line at a time, which would split a `cwd` that holds a newline. Ask `uses_asdlc` of `cwd` by itself, then of each folder that `pushed` prints, and refuse when any uses asdlc. `pushed` still gets `cwd` as its base.

Leave `called`, `written`, what is matched as a merge or a push, the `write` hook and `README.md` as they are. Where the header comment or a function's comment says how the folder is read, keep it true.

The script has to work with the `awk` of macOS and of Linux. Decoding builds bytes with `%c`, which has to give one byte each under `LC_ALL=C`. `just check` runs the tests with the `awk` of the machine it is on only.

A relative `git -C` folder is still resolved against `cwd` and passed back one to a line, so under a `cwd` with a newline it is not found. That affects only a push into a repository other than the one at `cwd`, which R1 and R2 do not cover.

The spec's area of concern C1, a folder name that is not UTF-8, is open and Bruk Habtu owns it. Neither requirement waits on it. Add nothing for such names and no test of them.

Add the tests to `tests/test_gate.py`, under both `merge` and `guard`:

- Make each repository by copying the `repository` fixture to a folder whose name holds one of: a double quote, a backslash, a tab, a newline inside, a newline at the end, and `é`. Call from its top and from a folder below (`below`).
- Write each input both ways where JSON allows it: `json.dumps` with `ensure_ascii` true and false, and, by replacing text in the dumped input, `\u0022` for `\"` and `\u005c` for `\\`. Add a character outside the basic plane, for the surrogate pair.
- A push with no current command is refused in `refuse_a_push`, before the broken-install lines are reached. So try a push twice: with the `broken` fixture, and with a command in `own_folder` that has its `installed` marker and exits 1. Only the second reaches the broken-install lines with a push.

The size is 5 because of the moving parts: a JSON decoder written in `awk` that has to behave the same in two implementations of it, one of them not run by `just check`, two places that refuse, and every folder name, plain ones too, going through the new code. A mistake lets a push through or refuses one in a repository that does not use asdlc.

## Done when

- One shell function in `run-gate` reads the folder, both `refuse_a_push` and the broken-install lines use it, and neither uses `sed` for `cwd`.
- `tests/test_gate.py` shows `git push` and `gh pr merge 5` refused under `merge` and `guard`, from the top and from below, for each character above, however it is written, with a character outside the basic plane among them.
- The same is shown for a call to each tool in `MERGE_TOOLS`.
- A push is shown refused both with the `broken` fixture and with a marked command in `own_folder` that exits 1.
- The same calls from a repository under the same names whose `main` holds nothing under `intent/` are let through, with exit status 0 and nothing on stderr.
- A test shows that a `cwd` inside `tool_input`, and one written inside a string, do not replace the call's own.
- A test shows that a cut-off input whose `cwd` comes first is still refused from such a folder.
- `just check` exits 0.
