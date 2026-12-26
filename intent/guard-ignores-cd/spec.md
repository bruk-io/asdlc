---
kind: spec
---
# Spec: A push after a cd is judged in the checkout it pushes from

## Requirements

### R1: A push after a `cd` is judged in the checkout at the folder the `cd` leads to
- replaces: push-behind-shell-syntax-seen.R4

`cd <clone> && git push`, and the same with `;` or a new line between them. A relative folder is taken from the folder before it, `~` is the home folder, a `cd` with no folder goes home, and `git -C` adds to what `cd` led to.

A push that `push_folder` finds, and that the shell runs, is still judged, a here-document given to a shell and a push whose words hold a `$(...)` included. Its checkout is the one `push_folder` gives, unless this requirement gives another or R4 refuses it.

### R2: A `cd` that ends with its subshell does not move a later push

A `cd` inside parentheses, in a pipeline, in a background job or in the body of a function. A push inside the same parentheses is judged where the `cd` led.

### R3: When one line that changes folder pushes more than once, every push is judged

The line is refused when the guard denies any of them.

### R4: A push whose folder cannot be worked out is refused

The folder cannot be worked out when it is written with a variable or a command substitution, when it is `cd -`, when `pushd` or `popd` set it, or when no folder of that name exists as the hook runs. The same holds for the folder of `git -C`. A later `cd` to an absolute path is worked out again.

### R5: That refusal says the folder could not be worked out and how to push so that it can

It names the folder as the line wrote it, and asks for the push as a command of its own, `git -C <absolute path> push`.

### R6: A push on a line with no `cd`, `pushd`, `popd` or `git -C` is judged as now

Whether it is judged at all, the checkout it is judged in and the verdict are what they are today.

## Design

This starts from the code `push-behind-shell-syntax-seen` leaves. There `push_folder` in `src/asdlc/domain/shell.py` reads as it did before, a second reading beside it finds commands as `parts` does and gives every push without following `cd`, the guard judges every folder either of them gives, and the guard's handler in `plugins/asdlc/hooks/hooks.json` has no `if` filter.

- The second reading follows `cd`: each push runs in the folder the `cd`s before it and its own `git -C` add up to (R1, R3). A `cd` in parentheses, a `$(...)`, a here-document given to a shell, a pipeline or a background job does not move what follows it (R2). It marks a folder that cannot be worked out (R4).
- The answer `push_folder` gives does not follow `cd`. It is dropped only when the second reading has read, at the same place in the line, every push with that same `git -C` folder that `push_folder`'s way of splitting the line finds. Those are then judged where the second reading says (R1). In any other case it is judged as now, so a push that only `push_folder` sees is not lost (C7).
- `parts` answers as it does today, so the merge gate does not change.
- `src/asdlc/cli.py`: the guard hook refuses a push of the second reading whose folder is marked or is not there (R4), a plain push with `git -C` among them. It judges the rest as it judges each folder now.
- `src/asdlc/presentation/hook.py` words the refusal of R5 (new function).
- `plugins/asdlc/hooks/hooks.json` does not change.
- `tests/domain/test_shell.py` covers the reading, and `tests/test_cli.py` one `cd` into a second checkout and one refusal.

`push-behind-shell-syntax-seen.R4` is ended and R1 replaces it (C7). `guard-ignores-cd.R6` was ended by `push-behind-shell-syntax-seen.R3`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push from the session's own folder is judged as now. | This work judges a line with no `cd`, `pushd`, `popd` or `git -C` as it was judged before it. On a line with one of them, a push from the session's own folder can be judged or refused differently (C5) |

## Open questions from intent

### Q1: When the folder cannot be worked out, should the push be refused?
- answer: answered

From the intent: its proposed outcome is that a push that changes folder first "is judged on what it pushes, or is refused with the reason". So it is refused (R4, R5). Where this meets a requirement in force is C1.

## Areas of concern

### C1: A refused push may be from a repository that does not use asdlc
- owner: Bruk Habtu

`unaccepted-work-on-main.R12` says that in a repository with no `intent/` on its `main`, nothing is refused. The intent says a push that cannot be judged is refused. When the folder cannot be worked out, which repository is pushing is not known, so `cd "$DIR" && git push` into a repository without asdlc is refused by R4. Refusing only when the session's own checkout uses asdlc would let the same line push an asdlc clone unjudged from any other session. Proposed: keep R4, and read R12 as covering a repository that is known.

### C2: R4 refuses lines that run today
- owner: Bruk Habtu

`git clone <url> d && cd d && git push` and `cd "$DIR/repo" && git push` are refused, because the folder is not there, or not written out, when the hook runs. Agents write both. Proposed: accept it, since R5 says what to run instead.

### C3: The guard judges the branch checked out, which may not be what is pushed
- owner: Bruk Habtu

The outcome says "judged on what it pushes". The guard judges the branch checked out in the folder when the hook runs. `cd x && git switch spec/a && git push`, and `cd x && git push origin spec/a` from another branch, are judged on the wrong branch. The same is true today of a push from the session's own folder, which the constraint says is judged as now. Proposed: leave it out of this spec and take it as an intent of its own.

### C4: Some ways of changing where a push runs are not read
- owner: Bruk Habtu

`env -C`, `git --git-dir` or `--work-tree`, `bash -c`, an alias, a function or a script can push from a folder the reading does not see. A `cd` outside a function's body is taken to have run: `cd x || git push`, `false && cd x; git push` and `if false; then cd x; fi; git push` push from the session's own folder and are read as pushing from `x`. So the outcome does not hold for these.

**Decided 2026-12-25 by an agent in the owner's place:** accept it as the limit of reading a command.

Reason: which commands of a line run is not known before it runs.

Not taken: judging the session's own folder as well on every line with a `cd`, which refuses the push the intent says is refused for what another checkout holds.

### C5: The constraint is not met for every push from the session's own folder
- owner: Bruk Habtu

A push after `pushd x; popd` runs from the session's own folder and is refused by R4. So is `git -C "$DIR" push` where `$DIR` is that folder.

**Decided 2026-12-25 by an agent in the owner's place:** accept it.

Reason: R4 is accepted, and the refusal says how to push so that the folder can be worked out.

Not taken: working out what a variable or the folder stack holds.

### C6: With a failed install, a push after a `cd` is still judged by the session's folder
- owner: Bruk Habtu

`plugins/asdlc/scripts/run-gate` refuses a push when the command cannot run, and only when the session's own folder is in a repository that uses asdlc. From any other folder, `cd <asdlc clone> && git push` goes through. It is not judged and no reason is given to Claude as a refusal. Proposed: leave the script as it is, since it cannot read a command line, and accept the gap.

### C7: Following a `cd` moves a push that `push-behind-shell-syntax-seen.R4` keeps in place
- owner: Bruk Habtu

`push-behind-shell-syntax-seen.R4` says a push today's reading finds is judged in the same checkout as today. Today's reading does not follow `cd`, so it gives the session's own folder for `cd x && git push`, which R1 judges in `x`. Both cannot hold.

**Decided 2026-12-25 by an agent in the owner's place:** R1 replaces `push-behind-shell-syntax-seen.R4` and keeps the rest of its promise. The answer of today's reading is dropped only as the design says.

Reason: the intent's outcome is that a push that changes folder first is judged on what it pushes. Matching each push by its place keeps a push that the second reading misses.

Not taken: judging today's folder as well, which keeps the refusal for what another checkout holds; dropping it on any line with a `cd`, which loses a push that only today's reading sees; and comparing how many pushes each reading finds, which loses the session folder's push in `(cd x && git push); cat <<'EOF' | bash` with `git push` in the body.
