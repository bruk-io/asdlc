---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Decide which requirements are not accepted

## What to build

Step 1 of the plan: groundwork for step 2. Nothing a command prints changes yet.

In `src/asdlc/domain/requirements.py`:

- Add `Progress.NOT_ACCEPTED`, with the value `not accepted`.
- Add a function that takes documents and returns the ids of the requirements their specs hold, each qualified by its slug as `requirements` does it. Step 2 has `cli.py` give it the documents on `main`.
- Give `requirements` an argument for those ids, `None` by default. With `None`, nothing is marked, so `src/asdlc/domain/lint.py` and every other caller go on as they are. With a set, an empty one too, a requirement whose id is not in it has the progress `not accepted`, whatever it would otherwise read as. Its standing is worked out as now.
- Add a function that says whether a requirement belongs in the default list: its standing is in force and its progress is not `not accepted`.

In `src/asdlc/presentation/text.py`, `state` gives `not accepted` for such a requirement before it looks at the standing, so a replaced or retired one that is not on `main` reads `not accepted` too. `src/asdlc/presentation/data.py` needs no edit: it takes `state` from that function and `progress` from the requirement.

`src/asdlc/cli.py` is not changed here.

## Done when

- Tests in `tests/domain/test_requirements.py`, on plain documents, show that a requirement that would read as approved, planned, in tasks or built is marked when its id is not given and is not marked when it is.
- A test there shows that nothing is marked with `None`, and that an empty set marks every requirement.
- A test there shows that a marked requirement is not in the default list.
- A test in `tests/presentation/test_text.py` shows that a marked requirement that is replaced prints `not accepted`.
- `just check` passes.
