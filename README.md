# asdlc

Anthropic's [AI-native SDLC playbook](https://academy.claude.com/courses/ai-native-sdlc-playbook) as a Claude Code plugin. It does not cover all of it: see [what is not built](#what-is-built-and-what-is-not). Version 2 is a rebuild around one rule:

**A document is accepted when it is on `main`.**

An intent, its spec, its plan and its tasks are Markdown files in the repository. Each is added by a pull request and accepted by a person merging it. Nothing stores a status: draft, accepted, replaced and built are all read from the files and from git.

To change asdlc itself, start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Quickstart

From installing to a first change and a first measurement. Before the first step, have:

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Claude Code 2.1.295 or later
- [`gh`](https://cli.github.com/), signed in (`gh auth login`)
- a clone of a repository whose remote on GitHub is named `origin`, and whose `main` has a commit
- `user.name` and `user.email` set in git, as `asdlc` commits under them
- a setting on GitHub that requires a pull request to change `main`: under Settings, Rules, Rulesets, a branch ruleset with its enforcement status set to Active, the default branch added under Target branches, and "Require a pull request before merging" turned on. If you work alone, require no approval, since GitHub does not let you approve your own pull request.

Then:

1. Start Claude Code at the top of the clone and [install the plugin](#install):

   ```
   /plugin install asdlc --marketplace bruk-io/asdlc
   ```

2. Quit, and start a new session in the same folder. The plugin installs the `asdlc` command as the session starts.
3. Describe a problem you want solved, in your own words, such as "New users cannot tell how to reset their password." Claude loads the `capturing-intent` skill and writes an [intent](#the-chain) on the branch `intent/<slug>`. Answer what it asks, and say when the draft is right. It then commits, pushes and opens a pull request.
4. Review the pull request on GitHub and merge it with **Create a merge commit**, not a squash or a rebase. Merging is how you accept the intent, and Claude does not do it for you ([who may merge](#who-may-merge)).
5. Fetch, in a terminal in the clone:

   ```
   git fetch origin
   ```

6. Ask the session to run this. `asdlc` is on the session's `PATH`, not your terminal's:

   ```
   asdlc measure list
   ```

After that first merge, `time-to-intent`, `intent-survival`, `gate-waiting`, `time-to-first-merge` and `merged-per-week` have a value, and `repeated-mistakes`, a count of changes to `CLAUDE.md`, may read 0. Others need more of [the chain](#the-chain) first, or something the repository does not have, and their note says which. [Measures and evals](#measures-and-evals) says how to read them.

## The chain

```
intent/
  claims-status/
    intent.md            what is wanted, in the requester's words
    spec.md              numbered requirements, the design, what was decided
    plan.md              how the whole intent gets built, step by step
    tasks/
      01-status-endpoint/
        task.md          cut from a plan step; cites the requirements it delivers
      02-status-panel/
        task.md
        plan.md          only when sizing says the task needs its own
```

| Branch | Adds | Needs on `main` first |
|---|---|---|
| `intent/<slug>` | `intent.md` | nothing |
| `spec/<slug>` | `spec.md` | the intent |
| `plan/<slug>` | `plan.md` | the spec |
| `tasks/<slug>` | the `task.md` files | the plan |
| `task/<slug>/<task>` | the code, and the task's own plan | its `task.md` |
| `change/<slug>` | a small intent's plan and code together | the spec |
| `close/<slug>` | `closed.md`, which ends the intent | the intent |
| `archive/<slug>` | nothing: it retires documents | the documents it retires |

## Ending an intent

`asdlc intent close <slug>` ends an intent that is accepted, whether or not anything of it was built. It makes the branch `close/<slug>` from `main`, or switches to it, writes `intent/<slug>/closed.md` with git's `user.name` (or `--author`) as its author, and prints the path. Write the reason under `## Why`: lint asks for one. It commits and pushes nothing. It names on stderr the slug's open `intent/`, `spec/`, `plan/`, `tasks/`, `task/` and `change/` pull requests, or says that they could not be listed, and it closes none of them. It refuses an intent that is not on `main`, or is closed there already.

The intent is closed once a person merges that pull request. A `close/<slug>` branch changes `closed.md` and nothing else.

- The intent reads as `closed`, and so does each of its tasks that was not done. `task start` refuses them.
- Its requirements read as retired, and one already replaced still reads as replaced. What its spec replaces and retires stays as it was, built or not. It removes no code.
- No branch that builds it is made, and the guard denies every file on one, so work not yet pushed there cannot be pushed from it. A check that passed before the closing stays green until it runs again.
- Its slug is not used again, and no new intent names it as its parent. Its child intents stay open.
- An `archive/` branch cannot move or delete its documents. A closing merged by mistake cannot be undone on a branch the guard allows.

A command that reads `main` knows of a closing only once that `main` is fetched.

## What a document looks like

Flat frontmatter, then headings that other documents cite:

```markdown
---
kind: spec
policies: [pii-in-logs]
---
### R1: Status updates within 2 seconds of a change
- replaces: claims-status.R3
```

`R` is a requirement, `Q` an open question, `C` an area of concern, `Step` a plan step. A requirement's id is `<slug>.R<n>` and is never reused. A later spec ends an earlier requirement with `- replaces:`; the earlier spec is never edited.

`policies` is for naming the policy skills applied while the spec was written. In a repository with a policy in use, the spec skill reads each one before it writes the requirements, records those it applied with `asdlc spec set`, and says of each whether it was applied, did not apply or could not be read. A policy is what the adopting repository's `.asdlc/policies.md` lists, each with its owner:

```markdown
| Skill | Owner | Retired |
|---|---|---|
| pii-in-logs | Security team | |
| claudecode-authoring:authoring-skills | Bruk Habtu | yes |
```

A repository's own skill is named as its folder under `.claude/skills/` is, and a plugin's as `<plugin>:<skill>`. This plugin ships none (`pii-in-logs` is an example name). Lint checks the names: every name in a spec's `policies` is in the list, and each repository skill in use has its `SKILL.md`. A plugin's skill is checked against the list only, so a misspelt, renamed or removed one passes lint. Retire a policy by writing `yes` under Retired and leave its row, or every accepted spec that names it fails lint. A repository that already has names in its specs has to list them.

Lint also reads two sections, both named as the course names them:

- A plan's `## Files that change` lists the files it touches, one `- path` to a line.
- A spec's `## How each constraint in the intent is met` is a table with a row for every constraint the intent lists.

## Commands

```
asdlc <noun> <verb> [target] [flags]
```

A singular noun, a verb from a closed set, at most one positional (the target), and everything else a flag. `asdlc` alone lists the nouns, and `asdlc <noun>` its verbs.

| Command | Target | What it does |
|---|---|---|
| `asdlc intent new` | The new intent's slug | Starts an intent on its branch from the template. The branch's first commit is an empty one, so git holds when the intent began. `--author`, `--parent`, `--title` |
| `asdlc intent close` | An intent's slug | Starts its closing on `close/<slug>`, once the intent is on `main`. `--author` |
| `asdlc intent list`, `intent show` | none; an intent's slug | The intents and how far each has got: intent, spec, plan, tasks, built, closed |
| `asdlc spec new` | An intent's slug | Starts its spec on its branch, once the intent is on `main` |
| `asdlc spec set` | An intent's slug | Writes the policies the spec applied into its `policies`, and prints the file's path. `--policy` repeats, and with none given the list is `[]`. Refuses a name that is not a policy in use, and a spec already on `main` |
| `asdlc plan new` | An intent's slug, or `<slug>/<task>` | Starts the intent's plan, or a task's own plan. Run on `change/<slug>`, the intent's plan is written there |
| `asdlc task new` | `<slug>/<task>` | Cuts a task from a plan step. `--step`, `--size`, `--depends`; what it delivers is copied from the step |
| `asdlc task list`, `task show` | An intent's slug, or none; `<slug>/<task>` | The tasks and their state: waiting, ready, claimed, in review, done, closed |
| `asdlc task start` | `<slug>/<task>` | Starts a ready task: moves the checkout it is run in to the task's branch, pushes it, and opens a draft pull request. `--resume` picks up a task that is started already |
| `asdlc task stop` | `<slug>/<task>` | Runs the checks on a started task, pushes it, comments on its pull request, and marks it ready or a draft |
| `asdlc document check` | An intent's slug, or none for all | Lint: everything wrong in and between the documents |
| `asdlc document list`, `document show` | none; a document's path | The documents on `main`, and one of them as it is written. `document show --json` adds its marks and links: where each starts and ends, its kind and what it points at. It asks GitHub for the pages of the files and pull requests the document names |
| `asdlc policy list` | none | The policies in use, from `.asdlc/policies.md`: name, owner. A retired one is left out |
| `asdlc requirement list` | none | The requirements in force, leaving out any that is not on `main`. `--all` adds replaced and retired ones, and lists one that is not on `main` as `not accepted` |
| `asdlc requirement show` | A requirement id | One requirement in full, with what it replaced and what replaced it |
| `asdlc branch list` | none | The branches whose documents wait for a person: every open pull request against `main` that adds an intent, a spec, a plan, tasks or a closing. Each is `waiting`, or `sent back` until it has a new commit |
| `asdlc branch set` | a branch `branch list` gives | `--message` puts a comment on its pull request. With `--sent-back` the documents are sent back for that reason: the comment's last line names the commit, and the branch reads as `sent back` until it has a new one. `--merged` accepts the documents: it merges them into `main` at the commit `--commit` names, and refuses when the branch has moved or `branch show` gives a reason not to |
| `asdlc branch show` | a branch `branch list` gives | Everything a person needs to accept it or send it back: its newest commit, why it cannot be merged, its checks, what `document check` finds, each document whole, what changed in one that revises an accepted one, any other file it changes, and the comments. `--json` adds each document's marks and links |
| `asdlc branch new` | The new branch's name | Starts a branch from `main`, and refuses until the document it builds on is merged |
| `asdlc branch check` | A branch, or none for the current one | Guard: whether the branch changed only what its documents on `main` allow |
| `asdlc hook run` | A hook's name (`grant`, `guard`, `lint`, `merge`, `pre-push`, `revoke`, `write`) | Runs a hook on what it reads from standard input: a Claude Code tool call, or for `pre-push` the refs git names |
| `asdlc hook new` | A git hook's name (`pre-push`) | Optional: installs a git hook that runs the guard for pushes made by hand |
| `asdlc eval list`, `eval start`, `eval show` | none; a case's name, or none; none | The cases, a run of them (it spends money), and the pass rate over time |
| `asdlc eval new` | The new case's name | Drafts a case from a merged pull request, for a person to read over. `--pr` |
| `asdlc measure list`, `measure show` | none; an indicator's name | The course's indicators, and the changes behind one. `--since` |
| `asdlc version` | none | The version |

`asdlc spec new`, `plan new`, `task new` and `branch new` fetch first, so a document merged on the remote counts without a `git fetch` by hand. When the fetch fails they say so, and read what was last fetched. A repository with no remote is not fetched.

Every command takes `-h`, `--json`, `-q` (identifiers only), `-v` (diagnostics on stderr), `--no-color`, `--no-input` and `--root <folder>`.

- **stdout is the result and nothing else.** A check that finds nothing prints nothing.
- **A list is one record per line, tab-separated,** with no header: `requirement list` prints id, state, title.
- **`--json` is one array for a list, and one object for `intent show`, `task show`, `requirement show` and `version`.** `measure show` and `eval show` print lists.

| Status | Meaning |
|---|---|
| 0 | Success |
| 1 | The command ran and found something wrong |
| 2 | Bad usage |
| 3 | The target matched nothing |
| 4 | No git repository, or no `main` to compare with |
| 130 | Interrupted |

State is never stored. A task is claimed because its branch `task/<slug>/<task>` exists, in review because that branch has an open pull request (read through `gh`), and done because it was merged. A merge that brought only the task's own plan, `intent/<slug>/tasks/<task>/plan.md`, does not count. A pull request that is a draft does not count as open here, so its task reads as claimed until the pull request is marked ready. `asdlc task show` gives the link of the task's pull request, draft or not. A requirement is built when every task that delivers it is done. An intent with no task has its requirements and its stage read as built once `change/<slug>` is merged into `main`, by a merge commit, with at least one file outside `intent/`. A task of a closed intent that was not done reads as closed. This depends on pull requests being merged with a merge commit. `asdlc task list` and `asdlc task show` read which tasks exist from the remote's `main`, and fetch first. So a task on a branch that is not merged is not listed, and a task whose branch was pushed from another clone shows as claimed. When the fetch fails they say so, and read what was last fetched. A repository with no remote has its local `main` read.

Lint judges the documents and reads only files. The guard judges a change: the branch, the files it touched and what is on `main`. Neither runs a model, and both give the same answer every time. A gate, in this project, is a person's decision recorded as a merge; the guard is what stops work getting ahead of one.

Try them on the worked example: `uv run asdlc requirement list --all --root examples/claims`.

## Starting a task

`asdlc task start <slug>/<task>` starts a task that reads as ready on the remote. It fetches and moves the checkout it is run in (it makes no worktree) to a new branch, `task/<slug>/<task>`, from the remote's `main`. It makes an empty commit, `Start task <slug>/<task>`, so git holds when the task began. It pushes the branch, which is the claim: from then on the task reads as claimed in every clone. It opens a draft pull request, and prints the branch and the link.

It starts nothing in a checkout with uncommitted changes, when git cannot say what is uncommitted, with no remote, with a `gh` that cannot reach the pull requests, or with no checks on `main`. When it fails part way, it puts the checkout back and takes its branch off the remote, or says that the branch is left there. When two clones start one task at once, one push wins and the other start is undone.

`asdlc task start --resume <slug>/<task>` picks up a started task, from this clone or another. It moves the checkout to the branch as the remote has it, opens a draft pull request when there is none, and makes a ready one a draft again. Local work is kept and the remote's branch merged into it; on a conflict it prints the files, exits 1 and leaves the merge for you to commit before running it again. A resume whose merge fails with none left to finish is refused, and names what it left uncommitted.

The checks are the command lines in `.asdlc/checks` on the remote's `main`, one to a line, with `#` for a comment. They are what a task has to pass before its pull request is marked ready. In this repository the file holds one line, `just check`. `asdlc task stop` runs them, and no task is started without them.

`asdlc task stop <slug>/<task>` ends a piece of work on a started task, run in the checkout that is on its branch with nothing uncommitted. It refuses when git cannot say what is uncommitted. It merges the remote's branch for the task and then the remote's `main`, refuses a file the guard denies, runs every line of the checks, pushes, and adds what they printed to the pull request as a comment. The pull request is marked ready when every check passed and the checks changed no file, and is a draft otherwise. It prints the link and `ready` or `draft`, and exits 1 for a draft. In the output, the checkout, the main checkout and the home folder are written `<checkout>`, `<repository>` and `~`, and an output too long for the comment is cut from the top. `--message` adds text of your own.

Two rules about commits hold a pull request back: the intent's `plan.md` changes only in a commit that has code too, and a task of size 8 whose own `plan.md` is not on `main` yet starts with a commit of that plan alone. A commit that breaks one is refused while it is not pushed, and leaves a draft once it is. While such a task's branch holds only its plan, `task stop` runs no check and prints `plan`, for a person to read the plan.

One checkout holds one task at a time. To build tasks side by side, give each a session of its own in a worktree of its own, started with `claude --worktree <name>`, and run `asdlc task start` there.

## The loop workflow

This is not part of the plugin. `.claude/workflows/asdlc-loop.js`, a workflow script for this repository. Given `{root, repo}`, it takes every intent as far as it can go without a person: documents as pull requests, ready tasks built in clones of their own, three at a time, a review of each by another agent, and an intent for each defect found. It never merges, and returns what waits for the owner. `resume` lists started tasks to pick up. A review's verdict, and what a resumed builder reads on a pull request, count only when the account the run posts as wrote them. `asdlc-workflow-generator.js` can write it again, which runs models. It has also been edited by hand.

## Progress in the session

`/asdlc` opens a read-only pane beside the chat that shows where the work is. It is a hooks module of the plugin, so it is there once the plugin is installed.

| Command | Opens |
| --- | --- |
| `/asdlc` | what needs you, and the work in columns |
| `/asdlc full` | the same over the whole window, for five columns side by side |
| `/asdlc <slug>` | one intent |

Start the session at the top of a repository with a main branch. It asks about the session's project root; if every list comes back empty there, it asks again at the top of the git repository.

It shows intents waiting for a document, and tasks, in the columns NEEDS DOC, READY, CLAIMED, IN REVIEW and DONE. Below 100 columns they stack: IN REVIEW, READY, CLAIMED, NEEDS DOC, DONE. An intent that the tasks on main name and this checkout lacks is listed with what its tasks say, its title as `not in this checkout` and its requirements as `?`.

| Key | Does |
| --- | --- |
| `1`-`9` | open a card |
| `v` | switch between the columns and the intents view |
| `b` | go back from a card |
| `r` | read again |
| `d` | show or fold waiting tasks and built intents; on an intent card, done tasks and built requirements |
| `y` | on a card, copy the next command, PR link or branch |
| Esc | close |

Keys work while the pane has focus. `y` only copies; nothing is run.

It learns about asdlc only by running `asdlc`, and only these commands: `task list`, `intent list`, `requirement list --all`, `document check`, and `-h` to find the command. It also runs `git rev-parse` to see which main the tasks come from, which branch the checkout is on and, when every list is empty, where the repository's top is. `task list` runs `git fetch --prune`, which updates remote-tracking refs. It reads again every 60 seconds, and after a turn of the main session if the last read started over 20 seconds ago, only while the pane is up.

It looks for the command in this order: the plugin's `command` option, the session's copy under `$TMPDIR` (or `/tmp`), then `asdlc` on `PATH`. A configured command that does not run is passed over, and the pane says so with the reason.

Its limits:

- Open intent, spec, plan and tasks pull requests are not shown: asdlc's JSON does not report them.
- Intents and requirements come from the checkout; tasks come from `origin/main`, from local `main` when there is no `origin/main`, and from the working files when there is neither. On a branch, unmerged documents look accepted, and a checkout behind `main` shows old ones; the pane warns when the checkout is not on `main`.
- Without a working `gh`, no task shows as in review. The review count and missing PR links show as unknown.
- Measures are not shown.

The module hooks no tool call, so it cannot answer in place of the guard or the merge gate, and a test holds it to that. `claude plugin test plugins/asdlc` runs its tests. CI does, and `just check` does not.

## Review in Claude Desktop

An app for Claude Desktop that shows the documents that wait for you: an intent, a spec, a plan, tasks or a closing, each whole, with its requirements, questions and ids marked and linked. It also shows what changed in a document that is accepted already, what `asdlc document check` finds, the pull request's checks and its comments, and any document on `main`. It runs on your machine and learns everything from the `asdlc` command. It is in `packages/asdlc-mcp-app/` and is not part of the plugin.

It only reads for now: accept a document on GitHub, by merging its pull request.

You need what the [Quickstart](#quickstart) lists, and [Claude Desktop](https://claude.com/download). In a terminal:

1. Install the command and the app:

   ```
   uv tool install git+https://github.com/bruk-io/asdlc
   uv tool install --python 3.14 "git+https://github.com/bruk-io/asdlc#subdirectory=packages/asdlc-mcp-app"
   ```

2. Print the full path of each program, for the next step. Claude Desktop does not get your terminal's `PATH`, so it needs them:

   ```
   echo "$(uv tool dir --bin)/asdlc-mcp-app"
   echo "$(uv tool dir --bin)/asdlc"
   command -v git gh
   ```

3. In Claude Desktop, open Settings, then Developer, then **Edit Config**. In the file it shows, `claude_desktop_config.json`, add the app beside any server that is there already, with your paths and the clone to review:

   ```json
   {
     "mcpServers": {
       "asdlc": {
         "command": "/Users/you/.local/bin/asdlc-mcp-app",
         "args": [
           "--repository", "/Users/you/code/your-repository",
           "--asdlc", "/Users/you/.local/bin/asdlc",
           "--git", "/usr/bin/git",
           "--gh", "/opt/homebrew/bin/gh"
         ]
       }
     }
   }
   ```

4. Quit Claude Desktop and open it again.
5. In a new chat, ask "What asdlc documents wait for me?", or "Open the asdlc review".

To update both, run `uv tool upgrade asdlc asdlc-mcp-app` and restart Claude Desktop. When something is missing, the app says which program or setting it is.

## Who may merge

In a repository with `intent/` on its `main`, Claude cannot merge a pull request or push to `main` until a person allows it. To allow it, type `/asdlc:allow-merge` in the session. The grant lasts until the session ends, and covers the session's main agent only: never a subagent, and never another session. Claude cannot type it: the command is one the model cannot run.

What is refused without it: `gh pr merge`, `asdlc branch set --merged`, a `gh api` call to a merge route or a GraphQL merge, a GitHub MCP tool that merges, a `git push` that would move `main`, a GitHub MCP call to `push_files`, `create_or_update_file` or `delete_file` whose branch is `main`, or that names no branch, and a command that would record a grant itself. When the hook cannot run, a command that mentions a merge or a push is refused too, and so is such a call to one of those three tools, with a grant or without one. A `git push` is also refused, with a grant or without one, until the plugin folder's own `asdlc` command is installed: an earlier one is not asked. See [Install](#install).

The three tools are judged by the repository the call names, not the one the session is in: one found to have no `intent/` on its `main` is left alone, and one that cannot be looked up is refused. A call to another branch is not refused. `update_pull_request_branch` is not refused.

A tool that merges or turns on auto-merge is refused when the session's folder uses asdlc. When its input names an owner and a repository, it is also refused when that repository uses asdlc or cannot be looked up, wherever the session is.

This stops accidents, and is no sandbox. It judges the command it is shown, so a script, an alias or `bash -c` gets past it, and it knows nothing of what happens outside Claude Code. Require a pull request on `main` in the repository's settings, with no bypass actor, to stop a direct push that gets past it. That alone does not stop an agent merging a pull request. It needs Claude Code 2.1.295 or later: an older one lets a command through when the hook fails.

## Install

```
/plugin install asdlc --marketplace bruk-io/asdlc
```

When a session starts, the plugin installs the `asdlc` command with uv and puts it first on the session's `PATH`. The command comes from the commit the installed copy of the plugin was made from. A copy that came through claude.ai does not say which commit that is, so it gets the command of the release its `scripts/install` names. uv fetches that, Python 3.15 and click the first time a session starts from the copy. More Claude Code hooks call that command: lint after Claude writes a document, the guard before Claude runs `git push`, and the ones under [Who may merge](#who-may-merge). If the install fails and an earlier one is there, the session uses that and says so, and a fix to a hook may not apply until an install succeeds. With none, the session says why, and so does each hook when it cannot run.

In a repository that uses asdlc, Claude's `git push` is refused until the plugin folder's own command is installed, whatever an earlier one would answer. That is so after a failed install, and after `/reload-plugins` changes the plugin's folder. Start a new session with uv installed and the network up, or push by hand in a terminal.

### Getting changes

The plugin names no version, so every commit on `main` is an update. From a terminal:

```
claude plugin marketplace update asdlc
claude plugin update asdlc@asdlc
```

Then start a new session. With auto-update turned on for the marketplace (`/plugin`, then Marketplaces), Claude Code does this by itself, and **each merge to `main` changes shell hooks that run on your machine**, with nobody asking you first.

To tell which commit a copy is, read its version in `claude plugin list`, or the name of its folder under `~/.claude/plugins/cache/asdlc/asdlc/`. Both start with the first 12 characters of the commit.

A copy from claude.ai shows its commit in neither place, and nothing else in it does. To tell which release its command is, ask Claude to run `asdlc version` in a session: `1.0.0` is the release `v1.0.0`. The copy's hooks and skills can be newer than that release.

### Recovering from a bad copy

A broken hook can refuse every merge and push, or stop a session. Run these in a terminal, outside Claude Code:

```
claude plugin marketplace update asdlc && claude plugin update asdlc@asdlc   # take a fix
claude plugin disable asdlc@asdlc                                            # turn the plugin off
claude plugin uninstall asdlc@asdlc                                          # remove it
```

The Claude Code hooks cover agents. To cover pushes you make by hand as well, install the command for your own terminal and add the git hook:

```
uv tool install git+https://github.com/bruk-io/asdlc
asdlc hook new pre-push
```

The guard leaves a repository that does not use asdlc alone, whether it runs from the Claude Code hook, the git hook or `asdlc branch check`. A repository does not use asdlc when its `main` holds nothing under `intent/`, and no commit reached from `HEAD`, a branch or a tag holds or has held an asdlc document or a file under `.asdlc/`. The git hook also lets a push through from a repository with no `main`.

The guard before a push judges what is pushed, in the Claude Code hook and in the git hook alike: every branch the push sends, on the files it changed since it left `main`, whichever branch is checked out. A branch is judged under its name on the remote, and a push to `main` under the name of the branch sent. A deletion and a tag move no branch and are not judged. The git hook is told by git what is sent. The Claude Code hook reads it before the command runs, from the words of each `git push` and the repository as it stands then, and refuses a push of a branch whose changes it cannot read, such as one made earlier on the same line. It also refuses a push whose words do not say what it sends: one with a variable or a command substitution after `push`, and one that names no branch, or sends `HEAD` or `@`, after a `git switch` or `git checkout` of the same repository on the line. Run such a push as a command of its own, with each branch written out.

A hook file that an earlier version of asdlc wrote stays as it is, and goes on judging the checked-out branch, until it is written again. To do that, first upgrade the installed `asdlc` (`uv tool upgrade asdlc`), then run `asdlc hook new pre-push`. An older `asdlc` has no `pre-push` hook, so with the new script it stops every push until it is upgraded.

## Skills and evals

A skill tells Claude how to run one stage. Each lands with eval cases that judge whether Claude does the job with it.

| Skill | When it loads | What it leaves |
|---|---|---|
| `capturing-intent` | Someone describes a problem, or asks for work bigger than a handful of tool calls | `intent.md` on `intent/<slug>`, in the requester's words, as a pull request. It never merges |
| `generating-a-spec` | Someone asks for the spec, the requirements or the design of an intent | `spec.md` on `spec/<slug>`, as a pull request: checkable requirements, a design that names the code, each constraint and question dealt with, concerns with owners. It writes nothing until the intent is on `main`, and it never merges. It also revises a spec: on the draft's branch, or on a fresh one from `main` for an accepted spec |
| `generating-a-plan` | Someone asks for the plan of an intent, or how an accepted spec will be built | `plan.md` on `plan/<slug>`, as a pull request: the files that change, steps that say which requirements they deliver, the risks, and the proof for each requirement. It writes nothing until the spec is on `main`, and it never merges. It also revises a plan: on the draft's branch, or on a fresh one from `main` for an accepted plan |
| `generating-tasks` | Someone asks for the tasks of an intent, or to cut, split or size the work of an accepted plan | `task.md` files on `tasks/<slug>`, as a pull request: a task for each step, each with a size, what it depends on, and enough to build from alone. It cuts nothing until the plan is on `main`, nothing while a step has an open product question, and it never merges |
| `building-a-task` | Someone asks for a task to be built, or for a task's pull request to be picked up | The task built on `task/<slug>/<task>` through `asdlc task start` and `asdlc task stop`, as a pull request with the output of its checks. A task of size 8 stops after its plan. It never merges |

The cases are in `plugins/asdlc/evals/`, in the format `claude plugin eval` reads. `just eval` runs them three times each, with the plugin and without it, and writes a report under `plugins/asdlc/evals/results/`. `just eval --tag <skill>` runs one skill's cases. It spends money, so it is not part of `just check`. `just check` does read the cases: it fails when a skill lacks a case where it must act or one where it must stay out, or when a case has no pattern grader.

A second kind of eval replays a real task. A case is `.asdlc/evals/<name>.toml`: a starting commit, a prompt, the checks and the files it may change. `asdlc eval start` runs each in an isolated copy ([how](docs/eval-isolation.md)), with a $15 ceiling unless `--max-cost-usd` says otherwise, and records each run in `.asdlc/eval-results.jsonl`, which `asdlc eval show` and `asdlc measure` read. This repository keeps five under `.asdlc/evals/`.

A run is stopped when `eval start` is ended by SIGINT, SIGTERM or SIGHUP, when it runs past its time limit, or when it prints a line that shows it is not isolated. What a stopped run can still leave running ([what was tried](docs/eval-isolation.md#commands-left-by-a-stopped-run)):

- Stopping a run also ends the commands its `claude` started, except one whose parent had already ended.
- Where `ps` cannot list processes, only `claude`'s process group is killed.
- Linux was not tried.
- On macOS, with Claude Code 2.1.358: with `claude` stopped, a command in the background was still its descendant, so it is ended with the rest. At the budget limit, `claude` exited and the background command was not left running. A budget limit reached with a command whose parent had already ended was not tried.
- A SIGKILL of `asdlc eval start`, or a loss of power, still leaves everything running.

## Measures and evals

Both run on your machine and need no CI.

**Measures.** `asdlc measure list` works each value out, when you ask, from `main`'s commits, the closed pull requests on GitHub and the eval record. Nothing is stored. An indicator that needs telemetry, an incident tracker, a deployment or policy skills says so and prints no number. Read the values with these in mind:

- They are few, so each is printed with the number of changes behind it.
- `eval-pass-rate` says how the agent does now: the share that passed of the runs each case had in the latest `eval start` that holds a line of it, and the count is how many runs that is. A run that such an `eval start` was asked for and has no line for counts as not passed. So running a failed case again can raise it, and `--runs` is how to measure how often a case fails. `measure show eval-pass-rate` lists every run in the record, those with no line as `not recorded`, so it can print more lines than the count.
- In a repository with no GitHub remote named `origin`, the values worked out from pull requests have no number, and their note says so. When there is one and GitHub does not give what is asked, the note is `GitHub did not answer`.
- In a shallow clone, `time-to-intent`, `intent-churn`, `intent-to-spec`, `spec-rework`, `diff-matches-plan` and `repeated-mistakes` have no value: the history they are worked out from is cut off. When such a clone would leave out a pull request merged into another branch, every value worked out from pull requests is missing too, since its work may have reached `main` in the part that was cut off. asdlc does not fetch the rest of it.
- A pull request merged into a branch other than `main` is counted as merged only when `main` holds the last commit of its branch or its merge commit, as of the run. Work in a stack that has not reached `main` is counted once it does.
- The build measures count pull requests from `task/` and `change/` branches only.
- "First pass" leaves merges of `main` into a branch out of the commits that follow ready.
- The first review is the first by anyone but the author, which may be a bot.
- With `--since`, changes merged per week is the merges since that day over the weeks from its start, in UTC, until the command is run; without it, over the weeks from the first merge to the last; either way never less than one week.
- `--since` dates rework of an intent or spec by when the first spec or plan appeared, and an unmerged pull request by its opening.
- It asks GitHub for every closed pull request, so it takes a while.

**Eval cases** are real tasks replayed, in `.asdlc/evals/<name>.toml`: `from` (a commit), `prompt`, `checks`, `may_change`, `grading` with `graded_at`, and `allow`, the commands a run may use besides the checks. `asdlc eval new` drafts one from a merged pull request; read it over before you rely on it. A drafted case starts where the branch's first commit was made. When main was merged into the branch, it starts at the newest commit of main the branch holds, and is graded from the branch's last commit; when there is no one such commit, no case is written. These are not the skill cases under `plugins/asdlc/evals/`, which `just eval` runs.

`asdlc eval start` costs money. Its ceiling is $15 a time unless `--max-cost-usd` says otherwise: no run is given more than $4, and $1 is held back, because `claude` looks at its budget between turns only and a run can end a little over. A run passes when every check passes and nothing outside `may_change` changed. Before any check runs, a case is refused when a command in one of its checks names a program that does not exist: a name with no slash that `sh` cannot look up in the untouched copy, or an absolute path outside that copy with no file at it. A line that holds something that keeps a name from being read with certainty, such as `$(...)`, `for`, `case`, `.`, `export`, the word `install` or `command -v`, is not judged (`programs` in `src/asdlc/domain/shell.py` has them all), so a fallback can be written with `command -v`. A program the run installs is named by its path in the copy, such as `.venv/bin/tool`. Every check of a case is then run untouched. A case whose checks all pass there is refused, and so is one with a check that does not finish there within the time limit for a check, or that cannot be started. A check can bound itself in its own line, such as with `timeout` where the machine has it, so that it ends by itself and the case is run. The command exits 1 when the share that passed is under `--threshold`, which is every run unless said otherwise. Each is recorded in `.asdlc/eval-results.jsonl`, which git should ignore. The record stays in the checkout it was made in.

**An interrupted run.** When `asdlc eval start` is ended by SIGINT, SIGTERM or SIGHUP, a run whose `claude` had started and was not yet recorded is recorded as `failed` with the reason `interrupted`, so it counts as not passed. Its cost is the one `claude` printed, or else the run's limit, which can be more than was spent. SIGKILL and a loss of power are not covered: the run may be left going and unrecorded. The interrupt kills the process groups `eval start` started, so a program that leaves its group survives. `claude` starts its tools' commands in groups of their own, so those are left running, as `docs/eval-isolation.md` records.

**It is not a sandbox.** A run loads only the project's settings, with no MCP servers. Of your environment it gets `HOME`, `USER`, `PATH`, `TMPDIR` and `LANG` and nothing else, and its copy has no remote. But the checks, and any command in `allow`, execute code the run wrote, as you: it can read your files and use your logins. `docs/eval-isolation.md` says what was tried.

The first full run of this repository's five replayed tasks passed four (80%) on `claude-opus-5-6` and cost $4.23. It is one run of each, so it says little about how much the rate moves.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to set up a clone, make a change, check it and get it reviewed. [CLAUDE.md](CLAUDE.md) has the layout of the code and its conventions.

## What is built, and what is not

Built: the document format and its lint, scaffold commands, task and intent state read from git, requirements and lineage, the guard, lint after each document edit, the merge gate, `asdlc task start` and `asdlc task stop`, replay evals, the measures, the `/asdlc` progress view, the app for [Claude Desktop](#review-in-claude-desktop), the loop workflow, five templates and a worked example. Five skills, one for each row above, and `allow-merge`, which only a person can load.

Not built yet:

- **Several tasks at once, in the plugin.** It has no worker agent and no command that starts several tasks. Only the loop workflow does that, and only here.
- **Some measures.** `asdlc measure list` shows no value for one that needs what is not there, such as telemetry, an incident tracker, a deployment or policy skills, and says why.
- **Approval before a merge.** A ruleset on this repository's `main` requires a pull request and the CI check, and has no bypass actor. It requires no approval and no `CODEOWNERS` review.
- **Commit order, beyond two rules.** `asdlc task stop` holds a task to [two rules](#starting-a-task). The guard does not check that a plan was committed before the code.
- **Evals in CI.** Both kinds run by hand. Nothing runs them on a pull request or a schedule.
- **Pull request review.** No stage reviews a pull request. Only the loop workflow reviews one, and only a task's.
- **Policy skills.** Only the spec skill reads, applies and records a policy. No other skill does, and nothing checks that what a spec says conforms to one.
- **Maintain (stage 6).** Nothing is built: no detection, diagnosis, triage or eval from an incident.
- **Releases.** Version 1 had releases and review. Both are in git history and not carried over.
