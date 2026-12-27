---
kind: plan
---
# Plan: A broken install lets a push through from a folder with a quote in its name

## Files that change

- plugins/asdlc/scripts/run-gate
- tests/test_gate.py

## Order of work

### Step 1: Read the call's folder as the JSON means it
- delivers: R1, R2

`plugins/asdlc/scripts/run-gate` takes `cwd` out of the hook's input with the same `sed` line in two places: in `refuse_a_push`, which refuses a push when `command current` fails, and near the end, where a broken install's merge or push is judged. Add one shell function and use it in both. The spec asks this of whichever is built second, of this work and `old-install-judges-push`, and the latter is on `main`.

The function runs POSIX `awk` with `LC_ALL=C` over `$input`, and needs no `jq` and no Python:

- It reads strings as `called` and `written` do, cutting the input at its quotes and counting the backslashes before each, and tracks the depth of brackets. Only a `cwd` key at the top of the input counts, never one inside `tool_input` or inside a string. When there are several, the last wins.
- It decodes every JSON escape of the value: `\"`, `\\`, `\/`, `\b`, `\f`, `\n`, `\r`, `\t` and `\uXXXX`, a surrogate pair included, writing a `\u` escape out as its UTF-8 bytes. It decodes in one pass from left to right, so that the second half of `\\` never starts another escape.
- An input that does not read as a whole (cut off, or with brackets that do not match) still gives the folder when its `cwd` was read before the fault. It does not exit with nothing the way `called` does.
- A newline at the end of the name is kept. `$(...)` drops it, so the function prints the value followed by a `.`, and the caller takes that one character off with `${cwd%.}`.
- With no `cwd` to give, the caller looks in `.`, as now.

In `refuse_a_push`, the list of folders is read one line at a time, which would split a `cwd` that holds a newline. Ask `uses_asdlc` of `cwd` by itself, then of each folder that `pushed` prints, and refuse when any uses asdlc. `pushed` still gets `cwd` as its base.

Leave `called`, `written`, what is matched as a merge or a push, the `write` hook and `README.md` as they are. Where the header comment or the function's comment says how the folder is read, keep it true.

In `tests/test_gate.py`, add cases under both `merge` and `guard`. Make each repository by copying the `repository` fixture to a folder whose name holds one of: a double quote, a backslash, a tab, a newline inside, a newline at the end, and `é`. Call from its top and from a folder below (`below`).

- Write each input both ways where JSON allows it: `json.dumps` with `ensure_ascii` true and false, and, by replacing text in the dumped input, `\u0022` for `\"` and `\u005c` for `\\`. Add a character outside the basic plane, for the surrogate pair.
- Refused: `git push`, `gh pr merge 5`, and a call to each of `MERGE_TOOLS`.
- A push with no current command is refused in `refuse_a_push`, before the broken-install lines are reached. So try a push twice: with the `broken` fixture, and with a command in `own_folder` that has its `installed` marker and exits 1. Only the second reaches the broken-install lines with a push.
- Let through, with exit status 0 and nothing on stderr: the same calls from a repository under the same names whose `main` holds nothing under `intent/`.
- A `cwd` inside `tool_input`, and one written inside a string, do not replace the call's own. A cut-off input whose `cwd` comes first is still refused from such a folder.

## Risks

- A decoding mistake lets a push through, or refuses one in a repository that does not use asdlc. It now touches every folder name, plain ones too, in both places that refuse.
- The script has to work with the `awk` of macOS and of Linux. Decoding builds bytes with `%c`, which has to give one byte each under `LC_ALL=C`. `just check` runs the tests with the `awk` of the machine it is on only.
- A relative `git -C` folder is still resolved against `cwd` and passed back one to a line, so under a `cwd` with a newline it is not found. That affects only a push into a repository other than the one at `cwd`, which the requirements here do not cover.
- C1 is open, with Bruk Habtu as owner: a folder name that is not UTF-8 may not reach the hook as it is. No requirement here waits on it. This plan adds nothing for such names and no test of them. A choice other than the proposed one needs the spec and this plan revised.

## Proof

- R1: `tests/test_gate.py`, a push and a merge command are refused under `merge` and `guard` from the top and from below, for each character, however it is written, and the calls in a repository with no `intent/` are let through.
- R2: `tests/test_gate.py`, the same for each tool in `MERGE_TOOLS`.

`just check` exits 0.
