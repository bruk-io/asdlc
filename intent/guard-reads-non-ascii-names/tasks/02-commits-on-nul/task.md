---
kind: task
step: 2
delivers: [R5, R6]
depends: [01-changed-files-and-documents-on-nul]
size: 3
---
# Task: Read the commits of a range by NUL-separated names

## What to build

Step 2 of `intent/guard-reads-non-ascii-names/plan.md`. Today `commits` in `src/asdlc/io/git.py` sets `core.quotePath=false` and decodes strictly, so a name that is not UTF-8 raises `UnicodeDecodeError` in `asdlc task stop` before anything is judged.

Change `commits` to run `git log` with `--reverse --topo-order --no-merges --no-renames --name-only -z` and `--format=%x00%H%x1f%s`, without `core.quotePath=false`, and to read bytes. Split the whole output on NUL. With git 2.56 an empty field comes before each commit's `<id>\x1f<subject>` field, the names follow one to a field, and the first name has a newline in front of it. A name is never empty, so an empty field marks the next commit and no character in a name can split a record. Take off that one newline and no more, since a name may start with one. Decode each field as UTF-8 with replacement, and give each name through the function that quotes one name, added by the task `01-changed-files-and-documents-on-nul`.

`commits` returns what it returns today: `(id, subject, names)`, oldest first, and nothing when git fails. `read_start` and `_faults` in `src/asdlc/cli.py` call it and do not change. `faults` in `src/asdlc/domain/build.py` then judges a non-ASCII name as it judges an ASCII one.

This is the riskiest step of the plan: it changes how one commit's record is told from the next, and `faults` and the `left` commits of `read_start` depend on it. The layout of `git log -z --name-only` was looked at with git 2.56 only.

Tests go in `tests/io/test_git.py`, on a real repository. A name that is not UTF-8 is put in the index with `git update-index --add --cacheinfo` and a `\udcff` in the name.

## Done when

- `commits` gives a name that is not UTF-8 with U+FFFD for the byte, and raises nothing.
- ASCII names that hold a double quote, a backslash or a control character, among them `\x1e` and a newline, come in double quotes and split no record.
- An empty commit between two others has no names.
- The existing test of `commits` with `api/café one.py` still passes.
- `just check` passes with no existing test changed.
