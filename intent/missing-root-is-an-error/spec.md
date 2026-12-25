---
kind: spec
---
# Spec: A --root that does not exist or a wrong working folder passes document check

## Requirements

### R1: `asdlc document check` with a `--root` that does not exist exits 2 and says the folder does not exist

The message names the folder, on stderr, and stdout is empty.

### R2: `asdlc requirement list` with a `--root` that does not exist exits 2 and says the folder does not exist

The message names the folder, on stderr, and stdout is empty.

### R3: A bare `asdlc document check` from a folder below the repository's top does not exit 0 unless it has checked the documents under the top's `intent/`

Bare means with no `--root`. It holds for any folder below the top, one that holds an `intent/` of its own included, such as `examples/claims`. Whether the command then checks the top's documents or refuses is C1.

### R4: A bare `asdlc requirement list` from a folder below the repository's top does not exit 0 unless it has listed from the documents under the top's `intent/`

The same folders as R3, and C1 decides which of the two it does.

### R5: In a repository with no `intent/` folder and nothing else for the check to find, `asdlc document check` exits 0 and prints nothing

This is true at the repository's top, with no `--root` and with a `--root` that names the top.

### R6: With a `--root` that names a folder below the top that holds its own `intent/`, `document check` and `requirement list` read that folder's documents

## Design

Today `--root` defaults to `.`, its click type does not require that the folder exists, and `files.document_texts` in `src/asdlc/io/files.py` finds nothing under a folder with no `intent/`. So a wrong folder reads as a repository with no documents.

The change applies to `document check` and `requirement list` alone. Which other commands follow is C2.

- `src/asdlc/cli.py`: `universal` gives `--root` no default of its own in click, and records in `Options` whether the flag was given. With no flag the root is `.`, as today, so no other command behaves differently. `document check` and `requirement list` read four facts before they read any document: whether the root is a folder, whether the flag was given, whether the root is inside git's own folder, and where the root sits in its repository (`git.repository` and `files.inside`, which `_top` already uses).
- `src/asdlc/domain/roots.py` (new): a function from those facts to a refusal or nothing. A root that is not a folder is refused (R1, R2). A root that was not given and is inside git's own folder, such as `.git/`, is refused (R3, R4): `git rev-parse --show-toplevel` fails there, so `git.repository` gives no top, and without this refusal the folder would pass as one in no git repository. A root that was not given and is below the top is refused (R3, R4), as proposed in C1. Everything else is read as today: the top, any existing folder named by `--root` (R6), and a folder in no git repository, which has no top.
- `src/asdlc/io/files.py`: one function that says whether a path is a folder.
- `src/asdlc/io/git.py`: one function that says whether a folder is inside git's own folder, from `git rev-parse --is-inside-git-dir`.
- `src/asdlc/presentation/text.py`: the three messages. The one for a folder below the top names the top, and says to run the command there or to give `--root`. The one for a folder inside git's own folder says so, and says to run the command from the working tree or to give `--root`.

All three refusals are usage errors and exit 2, as `_top` does for a `--root` that is not the top of its checkout.

Nothing fails because `intent/` is absent, which is what keeps R5.

The `/asdlc` pane (`plugins/asdlc/hooks/register.tsx`) gives `--root` on every read, so these refusals leave it as it is. `just check` and `.github/workflows/ci.yml` run `document check` bare or with `--root examples/claims` from the top, which are both read as today.

Tests: each refusal is a unit test on plain data in `tests/domain/test_roots.py` (new). `tests/io/` checks the new git function on a real repository. `tests/test_cli.py` covers one run of each command from a folder below the top, from inside `.git/`, with a missing `--root`, and with a nested `--root`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A repository that has no `intent/` folder yet still passes `asdlc document check`. | R5. No refusal looks for `intent/`. |
| `--root` still names a folder below the repository's top that holds an `intent/` of its own, such as `examples/claims`. | R6. A `--root` that is given and exists is read as today. |

## Open questions from intent

### Q1: From a folder below the repository's top with no `--root`, should the command check the repository's documents or refuse?
- answer: carried

Carried to C1. The intent asks only that it does not pass unchecked, and nothing in the code settles which.

### Q2: Which other commands that take `--root` should behave the same way?
- answer: carried

Carried to C2.

## Areas of concern

### C1: A bare run below the top can be refused or can read the top, and the owner has not said which
- owner: Bruk Habtu

R3 and R4 hold either way. Proposed, and what the design says: refuse. The person learns that they were in the wrong folder, and no run reads documents other than the ones they stood in or named. It changes one habit: a bare run from inside `examples/claims` reads the example today, and would need `--root .`, which counts as given.

The other choice is to read the top. A bare run then works from anywhere in the checkout, but from inside `examples/claims` it would judge the repository's documents and not the example's, and say nothing of it. Choosing it changes the refusal for a folder below the top in the design. The refusal inside git's own folder stays, since git gives no top there, and R6 stays.

Decided 2026-12-25 by an agent in the owner's place: refuse, as proposed and as the design says. Not taken: reading the top's documents, which from a folder such as `examples/claims` would pass or fail on documents other than the ones the person stood in, and say nothing of it. A refused run says where to run it, or to give `--root`.

### C2: Other commands that take `--root` would still report an empty result for a missing or wrong folder
- owner: Bruk Habtu

Every command takes `--root`. On main, `asdlc intent list` with a `--root` that does not exist exits 0 with no output, as the two commands in this intent do. `intent show`, `requirement show`, `task list`, `task show` and `policy list` also read from that folder. Proposed: this spec changes the two commands the intent's outcomes name, and the owner says whether the reading commands follow, here or in an intent of their own.

Decided 2026-12-25 by an agent in the owner's place: change `document check` and `requirement list` alone, the two commands the intent's outcomes name, and capture the other reading commands as an intent of their own. Not taken: changing them here, which needs requirements the intent does not ask for.

### C3: A `--root` that names an existing folder with no `intent/` still passes
- owner: Bruk Habtu

`asdlc document check --root src` reads nothing and exits 0. The intent's problem covers being pointed at the wrong place, but its outcomes name only a `--root` that does not exist and a run from below the top. No requirement here covers it. Proposed, if it should be covered: refuse a `--root` below the top that holds no `intent/`. That leaves a repository with no `intent/` passing at its top.

Decided 2026-12-25 by an agent in the owner's place: leave a `--root` that names an existing folder with no `intent/` passing, as it does today. Not taken: refusing one below the top, which the intent's outcomes do not ask for and which would refuse a new project in a subfolder that has no documents yet.
