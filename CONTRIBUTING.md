# Contributing to asdlc

This is the starting point for anyone who changes this repository, whether a person or an AI agent. It covers setting up, making a change, checking it and getting it reviewed. Using the plugin in a repository of your own is a different subject, and the [README](README.md) covers it.

## Set up

You need push access to this repository. The process claims work by pushing branches to it, so it cannot be followed from a fork.

Install these first:

| Program | Needed for |
|---|---|
| `git` | Everything. Set `user.name` and `user.email`, because `asdlc` commits under them |
| [`uv`](https://docs.astral.sh/uv/getting-started/installation/) | Running the package and its tests. It fetches Python 3.15 and the other dependencies |
| [`just`](https://github.com/casey/just#installation) | The recipes in the `justfile`, such as `just check`. `uv tool install rust-just` installs it |
| [`gh`](https://cli.github.com/) | `asdlc task start` and `asdlc task stop`, which open and update pull requests. Sign in with `gh auth login` |
| [Claude Code](https://code.claude.com/docs/en/setup) | The checks on the plugin, the skills and the evals. It has to be 2.1.295 or later |
| `node` and `jq` | The tests of the loop workflow, which are skipped when either is missing |

Then clone the repository and run the checks once, so that you know they pass before you change anything:

```
git clone https://github.com/bruk-io/asdlc
cd asdlc
just check
```

Run them as an ordinary user. Two of the tests in `tests/test_install.py` fail for root, because they take away the permission to read a file or change a folder, and root is not held to either.

If you work in Claude Code, install two plugins and then start a new session. The first is asdlc itself, whose skills write the documents and build the tasks:

```
claude plugin marketplace add bruk-io/asdlc
claude plugin install asdlc@asdlc
```

The second holds the policies that a spec in this repository has to follow. `.claude/settings.json` enables it but does not install it, so run this once in your checkout. Until you do, a spec you write says which policies could not be read.

```
claude plugin install claudecode-authoring@knowhere --scope project
```

## Make a change

Every pull request to this repository uses the `asdlc` tool and follows its process. A document is accepted when a person merges it into `main`, and nothing that builds on a document starts before that merge.

In a checkout, `uv run asdlc` runs the command from your working tree. In a Claude Code session with the plugin, `asdlc` is on the `PATH`.

Each step below is a pull request of its own, and waits for the one above it to be merged. The commands make the branch and the file. You write the file, commit it, push it and open the pull request.

| Step | Command | Branch |
|---|---|---|
| Say what is wanted | `asdlc intent new <slug> --title "<title>"` | `intent/<slug>` |
| Say what must be true, and the design | `asdlc spec new <slug>` | `spec/<slug>` |
| Say how it gets built, step by step | `asdlc plan new <slug>` | `plan/<slug>` |
| Cut the plan into tasks | `asdlc task new <slug>/<task> --step <n> --size <size>` | `tasks/<slug>` |
| Build a task | `asdlc task start <slug>/<task>`, then `asdlc task stop <slug>/<task>` | `task/<slug>/<task>` |

`asdlc task start` also pushes the branch and opens a draft pull request. `asdlc task stop` runs the checks, pushes your commits and marks the pull request ready if everything passed. The README says more under [Starting a task](README.md#starting-a-task).

Two kinds of change take a shorter path:

- **A small intent** still has an intent and a spec. Once the spec is on `main`, run `asdlc branch new change/<slug>` and then `asdlc plan new <slug>`. Commit the plan first and the code after it, and open one pull request for both.
- **A small fix**, such as a typo, a change of wording or a one-line bug, needs no document. Run `asdlc branch new fix/<name>`, make the fix and commit it, then push the branch and open a pull request. A branch like this may change anything except the documents under `intent/`.

To end an intent that will not be finished, run `asdlc intent close <slug>`. The README lists every branch and what each one waits for under [The chain](README.md#the-chain).

The code's layout, its conventions and the grammar of the command are in [CLAUDE.md](CLAUDE.md). They apply to people as much as to Claude, so read them before you change code.

## Check it

`just check` runs most of what CI runs. CI also runs four checks that it leaves out, so a change can pass `just check` and still fail. These are all of them:

| CI checks | Run it yourself | In `just check` |
|---|---|---|
| The example's documents | `uv run asdlc document check --root examples/claims` | Yes |
| This repository's documents | `uv run asdlc document check` | No |
| Formatting | `uv run ruff format --check .` | Yes |
| Lint | `uv run ruff check .` | Yes |
| Types | `uv run mypy` | Yes |
| The Python tests | `uv run pytest -q -n auto` | Yes |
| The branch changed only what it may | `uv run asdlc branch check`, once your work is committed | No |
| The marketplace and plugin manifests | `claude plugin validate .` and `claude plugin validate plugins/asdlc` | No |
| The hooks module's tests | `claude plugin test plugins/asdlc` | No |

`just format` fixes the formatting and whatever lint errors can be fixed automatically.

A change to a skill, a hook or `CLAUDE.md` also needs its evals run, which costs money. [CLAUDE.md](CLAUDE.md#commands) says which ones to run. An agent asks a person before it runs them.

## Get it reviewed

Reviews follow [REVIEW.md](REVIEW.md), which says what a review looks for and what has to be dealt with before a merge. Read your own change against it before you ask anyone else to.

GitHub accepts a merge into `main` once these are true:

- The change is in a pull request. Nobody can push to `main` directly.
- CI's `check` job has passed.
- The branch is up to date with `main`. If it has fallen behind, merge `main` into it.

No approval is required, so the merge itself is the decision. A person makes it. Claude cannot merge here unless a person allows it for the session, as the README says under [Who may merge](README.md#who-may-merge). Pull requests go in with a merge commit, because `asdlc` reads what was accepted and what was built from those commits.
