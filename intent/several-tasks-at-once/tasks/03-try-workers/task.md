---
kind: task
step: 3
delivers: []
depends: [01-fetch-tries-again, 02-two-ready-tasks-scaffold]
size: 5
---
# Task: Try that workers can do what the design needs

## What to build

Step 3 of the plan, groundwork for step 4 and the trial that C4 in the spec proposes. The output is `docs/several-builders.md` (new), written as `docs/eval-isolation.md` is.

**Do not start this until the owner has said who runs it and what it may spend.** It needs real sessions, a newly loaded agent, someone watching the prompts and money spent, so a builder does not run it by itself.

On task 02's repository, built outside any checkout of this one, with a throwaway agent and case that are not committed, try:

- that a subagent with `isolation: worktree` can run `asdlc task start` and `asdlc task stop`, in a session and inside an eval run;
- the name that `skills` needs for a plugin's skill, and that the skill is loaded from the start;
- which branch the worker's worktree starts from, and that after `git switch --detach` there `--resume` works;
- that an Agent call with `isolation: "worktree"` and no `name` launches a subagent and not a teammate, with agent teams enabled;
- whether graders see a worker's tool calls;
- two workers at once, three times over;
- what a check's processes do when the Bash call that runs `task stop` times out, or the worker is stopped;
- what the person is prompted for.

Write the commands, what was seen, the agent frontmatter and case settings that worked, and the cost. The repository is public: no local path, account detail or secret.

Stop, and take it back to the owner and the spec (C4, C6) before step 4, when the worktree cannot be made in an eval run, a worker cannot run `task start` or `task stop`, the skill cannot be preloaded, graders cannot see a worker's calls, or two workers clash.

It is a 5 for its unknowns: it rests on Claude Code behaviour that was read about and not tried. It is not split: every question is tried on the same repository with the same throwaway agent and case, and step 4 needs all the answers together.

## Done when

- `docs/several-builders.md` answers each thing listed above, with the commands and what was seen.
- It says for each of the five stop conditions whether it held.
- It gives the agent frontmatter and case settings that worked, and what the trial cost.
- It holds no local path, account detail or secret.
- No throwaway agent or case is committed.
- `just check` passes.
