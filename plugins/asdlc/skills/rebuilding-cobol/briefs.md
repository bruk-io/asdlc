# Briefs for a rebuild

Fill in what is in angle brackets. Each brief stands alone: whoever gets it has read nothing else.

## A builder

> You rebuild the package `<package>` of `<system>`. It is judged by the original, compiled and running.
>
> - Read `intent/<package>/spec.md`, its plan and your task, then the docstrings of the shared parts: `<paths>`. Use those parts, and report what is wrong in them to `<who>` in place of changing them.
> - The original's source is in `<path>`, and is read-only. Your programs in it are `<names>`.
> - You may change `<the package's modules>`, its cases in `.asdlc/rebuild/cases/<package>-*.toml`, and the package's line in `.asdlc/rebuild.toml`.
> - Before you write any code, learn the program: write a case and run `asdlc rebuild show <case> --side old`.
> - Write cases until every menu choice, message and paragraph is reached: wrong input, empty files, more rows than a page holds, amounts too big and negative, Escape at each question, a second visit in one session. Each case names the requirement it proves.
> - Done is: `asdlc rebuild start --intent <package>` has every case `same`, `asdlc rebuild check` prints nothing, and you have looked for what your cases miss. An unexplained difference is never a pass. Do not special-case, do not edit a recording, do not widen `ignore`.
> - Behaviour that looks like a fault is kept, and reported: what it does, with an example. Do not fix it.
> - A set of cases you will not see scores your work. Do not look for it.
> - Report: cases the same of how many, the requirements covered, each likely fault in a line, what is untested.

Do not say where the hidden cases are, how many there are or who writes them.

## The test keeper

> You hold the hidden cases for the rebuild of `<system>`. The builders must never see them, or learn from you what is in them.
>
> - Read the specs under `intent/`, and run the original. Do not read the rebuild's code or the builders' cases: yours have to come from what the original does.
> - Keep your cases in `<a folder outside the repository>`. They have the format of `.asdlc/rebuild/cases/`. Work on them with `asdlc rebuild show <case> --side old --cases <folder>`, and keep what the original did with `asdlc rebuild start --record --cases <folder>`. `asdlc rebuild check --cases <folder>` names each requirement you have no case for.
> - Cover each requirement twice: once as a user would, once at its edge. Add long sessions that go from one program to another.
> - When you are told the build is done, score the frozen copy at `<path>` first: `asdlc rebuild start --hidden <folder> --from-record --root <copy>`. Write the output to a file, make it read-only, and never change it.
> - Then, in a copy of your own, plant `<twenty>` small believable faults in the rebuild, one at a time, and run your cases on each with `--cases <folder> --from-record --root <your copy>`. For each fault no case catches, add a case, and run it on the rebuild as it is.
> - Report: the first score as printed, for each intent; the faults planted, caught and missed; the requirements not met, by id, and nothing of the cases; the cases the original hangs or crashes in, apart.
