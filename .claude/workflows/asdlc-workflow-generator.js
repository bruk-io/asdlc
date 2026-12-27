export const meta = {
  name: 'asdlc-workflow-generator',
  description: 'Write the saved workflow .claude/workflows/asdlc-loop.js from how asdlc works in this repository now',
  whenToUse: 'After the asdlc skills, commands or guard change, to regenerate asdlc-loop. args: {root: absolute path of the checkout to write in}',
  phases: [{ title: 'Read' }, { title: 'Write' }, { title: 'Review' }],
}
const root = args && args.root
if (!root) throw new Error('pass args {root: "/absolute/path/to/checkout"}')
const OUT = `${root}/.claude/workflows/asdlc-loop.js`
const SAFE = `Work only in ${root}. Do not commit, push or write to GitHub. Never run 'claude', 'asdlc eval start' or 'just eval'.`

const PROCESS = await agent(`${SAFE}\nRead CLAUDE.md, README.md, every skill under plugins/asdlc/skills, src/asdlc/cli.py and src/asdlc/domain/guard.py and build.py. Describe exactly how work moves through asdlc: each document and branch, the command that creates each thing (with its real flags), the merge gates and who passes them, how a task is claimed, built, checked and finished, and what an agent must never do. Quote commands exactly.`, { phase: 'Read' })

const REQUIRED = `The workflow it must write, saved at ${OUT}:
- meta.name 'asdlc-loop', a pure literal meta, plain JavaScript in the Workflow tool's script language (agent, pipeline, parallel, phase, log, args; no filesystem, no Date.now or Math.random; scripts cannot run commands, only agents can).
- args {root, repo, resume}: it moves every intent as far as it can go without a person. It first has an agent run 'asdlc intent list' and 'asdlc task list' and report state.
- A closed intent (stage closed) gets no next step and is never counted as having tasks still to cut, and a resume asked for a closed task is skipped.
- For each intent, the one next step: spec, plan or tasks as a pull request, following that skill; or building each ready task with 'asdlc task start' and 'asdlc task stop'.
- It never merges, approves or marks a merge grant. At a gate it stops and returns what waits for the owner.
- A pull request already open for a step means the step is waiting; it opens no second one.
- Documents are only created by asdlc commands, and no new kind of record or file is invented. A defect found becomes nothing but an intent for that specific defect ('asdlc intent new'), and it is fixed now only when the work in hand cannot go on without it.
- Every agent that changes files works in its own clone or worktree under a new temporary folder and deletes it when done, whether it succeeded or not; a final step lists any left and removes only those this run made.
- Each built pull request is reviewed by a different agent than the one that built it.
- Never runs 'claude', 'asdlc eval start' or 'just eval' (they spend money).
- Under 50 agents; log() anything skipped.
- resume is an optional list of task ids, and is the owner asking: only those started tasks are picked up, with 'asdlc task start --resume', reading the pull request's comments first. Nothing else is ever resumed. Every claimed task that is not being built is in what waits for the owner, with how to pick it up: one with a draft, with a closed pull request, with no pull request, or whose builder died or failed.
- A plan-only pull request (a size 8 task) gets no code review, and the owner is told that merging it marks the task done with nothing built.
- A review's verdict and findings are in what waits for the owner, not only in the results. Its comment starts 'asdlc-loop review: <verdict>', and a later run reviews an open, non-draft task pull request that has no such comment newer than its last commit.
- The repository is public, so only what the account the run posts as wrote counts (gh's viewerDidAuthor): for the verdict, and for the comments, reviews and inline review comments a resumed builder reads. The owner's words count only when the run posts as the owner. authorAssociation is not used: on an organisation's repository the owner is MEMBER, as any other member is. The filter is a --jq program in the gh command, so no agent reads anyone else's.
- Pull requests are read with one --jq filter and a --limit that cannot truncate, keeping only the open ones, each branch's newest when it was closed unmerged, and merged change/ ones.
- An open close/<slug> pull request holds that intent and its tasks. One closed unmerged holds nothing.
- Open task pull requests that change the same file are pointed out to the owner: the second merge may conflict.
- Branch names from agents are short names (no refs/heads/ or origin/), and the script does not depend on the agent getting that right.
- A branch made by an asdlc command tracks origin/main, so every push is 'git -C DIR/repo push -u origin <branch>', a command on its own, never a bare 'git push'. Only the prompts of agents that push carry a push command: a builder pushes through 'asdlc task stop', and a reviewer not at all. Agents use 'asdlc' from PATH, never the repository's own source.
- The agent that files defects is not given the rule that defects are only reported. It opens no intent where an unmerged intent/<slug> branch exists. The result returns every defect found, not only what was filed, and a blocking one is first in what waits for the owner even if filing fails.
- The cleanup step keeps, and reports, a clone holding uncommitted, unpushed or stashed work, such as a dead agent's; it removes the rest.`

let script = await agent(`${SAFE}\nHow asdlc works:\n${PROCESS}\n\n${REQUIRED}\n\nWrite that file at ${OUT}. Check it parses: copy it into a new temporary file, drop 'export ', wrap everything in an async function and run 'node --check'; delete the temporary file. Return the path and a short description.`, { phase: 'Write' })

const review = await agent(`${SAFE}\nReview ${OUT} against how asdlc really works (check the code, do not trust this summary: ${PROCESS}) and these requirements:\n${REQUIRED}\nLook for: a wrong command or flag, a path that merges or spends money, temporary folders left behind, agents racing in one checkout, a gate it would walk past. Fix what you find in the file, check it parses again, and return what you changed and what is still weak.`, { phase: 'Review' })
return { path: OUT, script, review }