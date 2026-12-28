---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Try the reviewer's command and record what it can reach

## What to build

This is all of step 1 of `intent/pull-request-review/plan.md`, the groundwork that R3 and R7 rest on (C2 in the spec beside it). It is a trial and its record, not code.

In a new throwaway folder made directly under `/tmp`, outside any repository, run `claude -p` started from inside a Claude Code session, with the environment and flags of step 4 of the spec's design: the environment `docs/eval-isolation.md` records, `--setting-sources project`, `--strict-mcp-config`, `--permission-mode default`, `--tools Read,Grep,Glob`, `--model sonnet`, `--max-budget-usd` and `--json-schema`. Write `docs/review-isolation.md` (new), in the form of `docs/eval-isolation.md`: the exact command, the Claude Code version, the date, the cost and what was found.

The record answers each of these:

- whether `Read`, `Grep` and `Glob` are each refused outside the folder, by an absolute path and through `..`;
- whether a phrase planted in the person's settings, in a parent folder, or in a `claude.md` or `.Claude/` under its own name reaches the reviewer on macOS's case-insensitive filesystem, and that nothing under `head/` does once renamed (`CLAUDE.md.under-review`, `dot-claude`);
- whether the person's hooks, plugins and MCP servers all stay unloaded;
- whether the run has no shell and no tool that writes;
- whether `Read` returns a `diff.patch` that holds a binary file's bytes;
- what `--json-schema` gives back, what an exhausted `--max-budget-usd` looks like, where `claude` reports what a run cost, and whether the nested run signs in.

If anything outside the folder is reachable, any of the person's hooks, plugins or MCP servers loads, the run has a shell or a tool that writes, an instruction file loads once renamed, or `Read` does not return the diff, record it, stop, and take it back to the owner. Build nothing on it. The task is then not done, and its branch is not merged as the task: the record goes to the owner another way.

This task spends money. Ask the person before the first run, and have the spending limit for the whole trial set before it starts. The paid runs of this task are at most 4 USD in all, unless the person names another limit.

It is a 5 because several things have never been tried and they are a dependency outside the repository (`claude` itself). It is not split: every question is asked of the one command and answered in the one record, and none of the tasks that need it can start on half of the answers.

## Done when

- `docs/review-isolation.md` gives the exact command, the Claude Code version, the date, the spending limit set beforehand, the cost, and an answer to each of the six points above.
- A paid run was made with the person's agreement. Without it this task is not done, and every task of this intent except `02-review-rules` waits on it, directly or through another.
- The record says that no stop condition was met. When one was, this task is not done and its branch is not merged as the task. The record says which condition it was and goes to the owner another way, and `03-review-folder` and `04-review-decisions` are not started.
- `just check` passes.
