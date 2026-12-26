---
kind: spec
---
# Spec: A push in a subshell, after then or &, or behind env or time is not judged

## Requirements

### R1: A push in any of the intent's five forms is judged

`(git push)`, `if true; then git push; fi`, `true & git push`, `time git push` and `env git push`, and the same with `git -C <folder> push` in place of `git push`. Judged means that the guard runs when Claude runs the line, and that a push it denies is refused with the reason. The checkout is the one the same push would be judged in if it were written plainly. When a line holds more than one push, each is judged.

### R2: A command that pushes nothing is not refused by the new reading

A push that is only text is not judged: quoted words, the words after a quoted or escaped `;`, `|`, `&` or parenthesis, a comment, plain text in the body of a here-document that no shell is given, anything in such a body whose delimiter is quoted or escaped, and, outside a body, a `$(...)` that single quotes or a backslash keep the shell from running.

### R3: This work changes nothing about how a line with one plain push and no `cd`, `pushd` or `popd` is judged
- replaces: guard-ignores-cd.R6

A plain push is `git push` or `git -C <folder> push`, with nothing before it but variable assignments. Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it.

`guard-ignores-cd.R6` also keeps whether any push on a line with no `cd`, `pushd`, `popd` or `git -C` is judged, which R1 changes, so it ends here.

### R4: A push that today's reading finds, and that the shell runs, is still judged

In the same checkout as today. This holds for a here-document given to a shell, such as `bash <<EOF` with `git push` in its body, and for a push whose words hold a `$(...)`, such as `git -c user.name=$(id -un) push`.

## Design

What the code does today, read on `main`: `push_folder` in `src/asdlc/domain/shell.py` splits a line at `&&`, `||`, `;`, `|` and new lines, and returns the first part that begins with `git push`. `parts`, in the same file, also splits at `&` and parentheses and drops `then`, `time`, `env` and the like, and finds the push in all five forms.

- `src/asdlc/domain/shell.py`: `push_folder` stays as it is, and a second reading is added beside it. The guard judges every folder either of them gives, so no push that `push_folder` finds today is lost, in whatever checkout it gives (R4). Nothing filters what it finds.
- The second reading finds commands as `parts` does and gives every push, so it finds the five forms (R1). A push's folder is what its own `git -C` says, or the folder the line is run in. It does not follow `cd`: that is `guard-ignores-cd`'s work.
- Where the second reading finds one push and it is plain, it adds nothing, and `push_folder`'s answer stands alone (R3). Plain here means that nothing but variable assignments comes before its `git`, after the start of the line or an `&&`, `||`, `;`, `|` or new line. So a push after `&` or a parenthesis, or behind a word such as `then`, `time` or `env`, is added. The parentheses of a `$(...)` in an assignment's value are part of the assignment, so `A=$(date -u) git push` is plain.
- The second reading takes no text for a command (R2). It does not read a `$(...)` that is in single quotes or behind a backslash, or the words of an array assignment, `a=(...)`. A `;`, `|`, `&` or parenthesis that is quoted or escaped is a word and does not start a command. It reads the body of a here-document, whatever its delimiter, only when the command it is written on is `bash`, `sh` or `zsh` reading its script from it.
- `parts` reads for the merge gate as it does today.
- `plugins/asdlc/hooks/hooks.json`: the two guard handlers, with their `if` filters, become one handler with none. The guard then starts for every Bash command and returns without judging when the line holds no push, as the merge gate does (R1). This does not depend on what an `if` filter matches.
- `src/asdlc/cli.py`: `_guard_hook` judges each folder of either reading as it judges one now, and denies the line when any of them is denied.
- `tests/domain/test_shell.py` covers the five forms, the plain pushes and the text that only mentions a push, which the second reading does not add, among it each of `;`, `|`, `&` and both parentheses, quoted and escaped, before `git push`, and a here-document that no shell is given with each kind of quoted or escaped delimiter. `tests/test_gate.py` covers that the guard's handler has no filter.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A command that pushes nothing is not refused. | R2 for what the new reading adds. Not met for text that today's reading takes for a push, which the guard now sees on every line (C6). With a failed install it is not met, today or after this work (C2) |
| A plain `git push` and `git -C <folder> push` are judged as now. | R3 and R4 for a line with one push and no `cd`, `pushd` or `popd`. Not met for a line with a second push, which is judged where today only the first is (C3) |

## Open questions from intent

### Q1: Does Claude Code start a hook with these `if` filters for each form above?
- answer: carried

Nothing in the intent or the code says, and it was not tried. It is in C1, where it is decided. The design does not depend on the answer, because the guard's handler has no `if` filter.

## Areas of concern

### C1: Which forms start a hook with an `if` filter is not known, and dropping the filter has a cost
- owner: Bruk Habtu

Claude Code's documentation says `if` is checked against each subcommand, strips leading variable assignments, and is best-effort. It does not say for every form above whether the filter matches, and none was tried. Without the filter, every Bash command starts the guard as well as the merge gate, which is one more process each time. The time it adds was not measured.

**Decided 2026-12-25 by an agent in the owner's place:** drop the filters.

Reason: the guard then judges at least what it judges now without depending on what an `if` filter matches, at the price of one more process for each Bash command.

Not taken: keeping filters and trying each form against them, which leaves any form not tried unjudged.

### C2: A failed install refuses commands that push nothing
- owner: Bruk Habtu

`plugins/asdlc/scripts/run-gate` refuses, in a repository that uses asdlc, any command whose payload holds `push` or `merge` when the command cannot run. It already does this for every Bash command through the merge gate, so dropping the guard's filter adds no refusal. It still conflicts with the constraint as written.

**Decided 2026-12-25 by an agent in the owner's place:** leave `run-gate` to the intent `broken-install-refuses-only-pushes`.

Reason: dropping the guard's filter adds no refusal to what the merge gate already refuses.

Not taken: changing the script here.

### C3: A line with two pushes is no longer judged as now
- owner: Bruk Habtu

The constraint says a plain push is judged as now. Today only the first push a line holds is judged, so in `git push; git -C <other> push` the second is not. R1 asks for every push to be judged, because `git push; (git -C <other> push)` would otherwise still pass unjudged. Such a line can then be refused where it runs today.

**Decided 2026-12-25 by an agent in the owner's place:** accept that every push of a line is judged.

Reason: it judges more, and a second push would otherwise go up unjudged.

Not taken: judging only the first push.

### C4: This and `guard-ignores-cd` change the same reading
- owner: Bruk Habtu

`guard-ignores-cd` is accepted and not built. Its design answers a line with no `cd`, `pushd`, `popd` or `git -C` by `push_folder` alone, and keeps the `if` filters. This spec judges more than that on such a line, and removes the filters. Its plan was merged in pull request 221. Step 2 of that plan delivers `guard-ignores-cd.R6`, which this spec ends, builds its own reading beside `push_folder`, and stops if the guard does not start with the `if` filters. Until it is built, `cd x && (git push)` is judged in the session's folder, as `cd x && git push` is today, so such a line can be refused, or let through, for the wrong checkout.

**Decided 2026-12-25 by an agent in the owner's place:** build this first, and revise `intent/guard-ignores-cd/plan.md` to start from this reading before its tasks are cut.

Reason: that plan's step 2 delivers `guard-ignores-cd.R6`, which this spec ends, reads lines in a way this adds to, and stops unless the guard starts with filters this removes.

Not taken: building `guard-ignores-cd` first, on a reading and filters this then replaces.

### C5: Other ways of writing a push are still not judged
- owner: Bruk Habtu

`time -p git push`, `env -i git push`, `bash -c`, backticks, an alias and a script are outside the five forms. A `$(git push)` in the body of a here-document whose delimiter is not quoted, and that no shell is given, is run by the shell and is not judged. Nor are the five forms in a body that reaches a shell another way, such as `cat <<EOF | bash` or `source /dev/stdin <<EOF`. `git -c k=v push` and `git --no-pager push` are read as pushes, and with no filter the guard now starts for them.

**Decided 2026-12-25 by an agent in the owner's place:** leave the rest to intents of their own.

Reason: none of these is judged by the reading today, apart from those R4 keeps.

Not taken: widening this intent beyond its five forms.

### C6: Text that today's reading takes for a push is now refused on more lines
- owner: Bruk Habtu

`push_folder` splits a line without minding quotes or here-documents, so it takes a line of text that begins with `git push` for a push, as in a commit message written over several lines. The `if` filters likely keep the guard from starting for such a command today. Without them it starts, and on a branch the guard denies the command is refused. This conflicts with the intent's first constraint, and with R2 read without its heading, which speaks of the new reading.

**Decided 2026-12-25 by an agent in the owner's place:** accept it, and read R2 as its heading says.

Reason: every rule that drops what `push_folder` finds can drop a push the shell runs, which R4 forbids. Three rounds of review of the plan did not give a safe one.

Not taken: dropping finds shown to be text, which can let a push through unjudged; keeping the `if` filters, which leaves forms unjudged (C1).
