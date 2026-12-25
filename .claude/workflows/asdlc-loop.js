export const meta = {
  name: 'asdlc-loop',
  description: 'Move every asdlc intent as far as it can go without a person, and stop at each gate',
  whenToUse: 'args {root: path of a local checkout, repo: GitHub owner/name}. Opens pull requests; never merges.',
  phases: [
    { title: 'State', detail: 'read intents, tasks, pull requests and branches' },
    { title: 'Documents', detail: 'spec, plan or tasks as a pull request' },
    { title: 'Build', detail: 'one agent per ready task' },
    { title: 'Review', detail: 'a second agent reviews each built pull request' },
    { title: 'Defects', detail: 'an intent for each defect found' },
    { title: 'Cleanup', detail: 'remove what this run left on disk' },
  ],
}

const MAX_AGENTS = 49
// Few at a time, so only a few clones are on disk at once.
const WIDTH = 3

const input = typeof args === 'string' ? JSON.parse(args) : args
if (!input || !input.root || !input.repo) throw new Error('asdlc-loop needs args {root, repo}')
const { root, repo } = input

const str = { type: 'string' }
const list = (items) => ({ type: 'array', items })
const obj = (properties, required) => ({ type: 'object', properties, required: required || Object.keys(properties) })

const DEFECT = obj({ slug: str, title: str, description: str, blocking: { type: 'boolean' } })
const FOLDER = obj({ runDir: str })
const STATE = obj({
  error: str,
  costlyChecks: list(str),
  intents: list(obj({ slug: str, stage: { type: 'string', enum: ['intent', 'spec', 'plan', 'tasks', 'built'] }, title: str })),
  tasks: list(obj({ id: str, state: { type: 'string', enum: ['waiting', 'ready', 'claimed', 'in review', 'done'] }, size: str, title: str })),
  uncut: list(str),
  pulls: list(obj({ branch: str, url: str, state: { type: 'string', enum: ['OPEN', 'CLOSED', 'MERGED'] } })),
  unmergedBranches: list(obj({ branch: str, where: str })),
  defects: list(DEFECT),
})
const DOCUMENT = obj({
  status: { type: 'string', enum: ['opened', 'waiting', 'failed'] },
  url: str,
  note: str,
  defects: list(DEFECT),
})
const BUILD = obj({
  status: { type: 'string', enum: ['ready', 'draft', 'plan', 'refused', 'failed'] },
  url: str,
  note: str,
  defects: list(DEFECT),
})
const REVIEW = obj({ verdict: { type: 'string', enum: ['no problems found', 'problems found', 'not reviewed'] }, findings: list(str), defects: list(DEFECT) })
const FILED = obj({ opened: list(obj({ slug: str, url: str })), skipped: list(obj({ slug: str, why: str })) })
const CLEANED = obj({ removed: list(str), remaining: list(str), note: str })

const RULES = `
Rules, all of them binding:
- Never merge or approve a pull request, never run 'gh pr merge' or 'gh pr ready', never put anything on main, and never grant or record a merge grant. A merge is the owner's decision.
- Never run 'claude', 'asdlc eval start' or 'just eval': they spend money.
- Never change, switch, fetch in or write to ${root}. It is the owner's checkout.
- Run no 'git worktree add'.
- Documents, their frontmatter and their branches are made only by asdlc commands. Invent no new kind of record or file.
- A defect (in asdlc, in this repository, or in a document) is only reported, in "defects": a slug of two to four words, a title, and what you saw. Do not file it or fix it, unless the work in hand cannot go on without the fix and your instructions below allow one. Set "blocking" when the work cannot go on without it.`

const workspace = (runDir) => `
Your own workspace, before anything else:
1. mkdir -p '${runDir}' && mktemp -d '${runDir}/a.XXXXXX' - call the result DIR.
2. gh repo clone '${repo}' DIR/repo, then mkdir DIR/tmp.
3. Do all work in DIR/repo. The shell's directory resets between calls, so start every command with: cd DIR/repo && export TMPDIR=DIR/tmp && ...
4. Use 'asdlc' from PATH; if the repository is asdlc's own source, 'uv run asdlc' also works. Give asdlc no --root.
5. Before you answer, whether you succeeded, were refused or failed, remove DIR with rm -rf. Remove nothing else.`

const skipped = []
const skip = (target, why) => {
  skipped.push({ target, why })
  log(`Skipped ${target}: ${why}`)
}

phase('State')
// The folder is made on its own, so that cleanup knows it even when a later agent dies.
const folder = await agent(
  `Run exactly: mktemp -d "\${TMPDIR:-/tmp}/asdlc-loop-run.XXXXXX" - and return the absolute path it prints as runDir. Leave the folder in place and do nothing else.`,
  { label: 'run folder', schema: FOLDER },
)
const runDir = folder ? folder.runDir.trim() : ''
if (!/^\/[^']*\/asdlc-loop-run\.[A-Za-z0-9]+$/.test(runDir)) {
  throw new Error(`No run folder was made (got '${runDir}'). Look for asdlc-loop-run.* under the temporary folder.`)
}

const documents = []
const builds = []
const documentResults = []
const buildResults = []
const waiting = []
const defects = []
let filed = { opened: [], skipped: [] }
let cleanup = null

try {
  const state = await agent(
    `Report the state of the asdlc repository ${repo}. Change nothing on GitHub or in ${root}.
${workspace(runDir)}
Then, in DIR/repo on main:
- 'asdlc intent list' gives intents (slug, stage, parent, title).
- 'asdlc task list' gives tasks (id, state, size, step, title). Its id is <slug>/<task>.
- 'asdlc document check': put in "uncut" each intent slug for which it reports a plan step with no task, only for intents whose stage is tasks or built. Report its other findings as defects.
- Also put in "uncut" an intent where every task of some plan step is a done spike (title starts "Spike:"): the rest of that step is still to be cut, and lint does not report it.
- costlyChecks: the lines of .asdlc/checks that run 'claude', 'asdlc eval start' or 'just eval', directly or through a recipe or script they call. Read them, run none.
- pulls: 'gh pr list --state all --limit 500 --json headRefName,url,state', with headRefName returned as "branch". Include every OPEN one, and every CLOSED or MERGED one whose branch starts intent/, spec/, plan/, tasks/, task/ or change/.
- unmergedBranches: branches with those prefixes that hold commits origin/main does not. Look at origin ('git branch -r --no-merged origin/main', where="origin") and at the local branches of ${root}, read only ('git -C "${root}" for-each-ref refs/heads'; one is unmerged unless 'git merge-base --is-ancestor <sha> origin/main' succeeds in DIR/repo; where="local").
Set error to "" on success. If a command fails so that the state cannot be trusted, say why in error.
${RULES}`,
    { label: 'state', schema: STATE },
  )
  if (!state) throw new Error('The state agent died.')
  if (state.error) throw new Error(`State could not be read: ${state.error}`)
  defects.push(...state.defects)

  for (const p of state.pulls) {
    if (p.state === 'OPEN') waiting.push({ target: p.branch, why: 'a pull request waits for the owner', url: p.url })
  }

  // Why a step on these branches must not be started, or null when it may be.
  const held = (branches) => {
    const number = (p) => Number(p.url.split('/').pop())
    for (const branch of branches) {
      const theirs = state.pulls.filter((p) => p.branch === branch).sort((a, b) => number(b) - number(a))
      const open = theirs.find((p) => p.state === 'OPEN')
      if (open) return { why: 'a pull request is already open', url: open.url }
      // Only the newest counts: a closed attempt that a later one replaced holds nothing.
      const closed = theirs.length && theirs[0].state === 'CLOSED' ? theirs[0] : null
      if (closed) return { why: `the owner closed ${branch} unmerged`, url: closed.url }
      const left = state.unmergedBranches.find((b) => b.branch === branch || b.branch === `origin/${branch}`)
      if (left) return { why: `${branch} (${left.where}) holds unmerged commits and has no open pull request`, url: '' }
    }
    return null
  }
  const consider = (target, branches, add) => {
    const reason = held(branches)
    if (!reason) return add()
    if (!waiting.some((w) => w.url && w.url === reason.url)) waiting.push({ target, ...reason })
    log(`Waiting ${target}: ${reason.why}`)
  }

  const NEXT = { intent: 'spec', spec: 'plan', plan: 'tasks' }
  for (const intent of state.intents) {
    const kind = NEXT[intent.stage] || (state.uncut.includes(intent.slug) ? 'tasks' : null)
    // A merged change/<slug> leaves a plan on main and no task: the intent is built.
    if (intent.stage === 'plan' && state.pulls.some((p) => p.branch === `change/${intent.slug}` && p.state === 'MERGED')) {
      skip(intent.slug, `change/${intent.slug} was merged, so there are no tasks to cut`)
    } else if (kind) {
      const branches = [`${kind}/${intent.slug}`, `change/${intent.slug}`]
      consider(intent.slug, branches, () => documents.push({ kind, target: intent.slug }))
    }
  }
  for (const task of state.tasks) {
    if (task.state === 'ready' && state.costlyChecks.length) {
      skip(task.id, `'task stop' would run a check that spends money: ${state.costlyChecks.join('; ')}`)
    } else if (task.state === 'ready') {
      consider(task.id, [`task/${task.id}`], () => builds.push({ kind: 'build', target: task.id, size: task.size }))
    } else if (task.state !== 'done') {
      log(`Not building ${task.id}: it is ${task.state}`)
    }
  }

  // Two agents have run; two are kept for defects and cleanup. A build costs two: builder and reviewer.
  let left = MAX_AGENTS - 4
  const work = []
  for (const item of [...builds, ...documents]) {
    const cost = item.kind === 'build' ? 2 : 1
    if (cost > left) {
      skip(item.target, `the limit of ${MAX_AGENTS} agents`)
      continue
    }
    left -= cost
    work.push(item)
  }
  log(`${work.length} steps to take, ${waiting.length} already waiting`)

  const SKILL = { spec: 'asdlc:generating-a-spec', plan: 'asdlc:generating-a-plan', tasks: 'asdlc:generating-tasks' }

  const writeDocument = (item) =>
    agent(
      `Write the ${item.kind} for the asdlc intent '${item.target}' and open its pull request.
${workspace(runDir)}
Load the skill ${SKILL[item.kind]} with the Skill tool and follow it, with one difference: no person is here to accept a draft, so the pull request is the draft. Commit, run 'asdlc branch check', push and open the pull request, and say in its description that nobody has seen the draft yet, listing carried questions, concerns and steps that wait.
If 'gh pr list --head ${item.kind}/${item.target} --state open' shows one, open no other: answer "waiting" with its link.
If the skill says to stop or to cut nothing, do so and answer "waiting" with what has to happen first.
A defect cannot be fixed on this branch.
${RULES}`,
      { label: `${item.kind}:${item.target}`, phase: 'Documents', schema: DOCUMENT },
    )

  const build = (item) =>
    agent(
      `Build the asdlc task '${item.target}' (size ${item.size}).
${workspace(runDir)}
Before starting, read intent/${item.target.split('/')[0]}/tasks/${item.target.split('/')[1]}/task.md on main. If it cannot be done without running 'claude', 'asdlc eval start' or 'just eval', do not start it: answer "refused" and say so.
Load the skill asdlc:building-a-task with the Skill tool and follow it. The clone is the session's checkout for this task. Use 'asdlc task start ${item.target}', never --resume, and 'asdlc task stop ${item.target}'. If start refuses, answer "refused" with its reason and build nothing.
Once start has succeeded, never remove DIR with work that is only there: commit it and run 'asdlc task stop ${item.target} --message "<what happened>"' first. If that will not push it, remove DIR all the same and say in "note" that the work was lost and why.
The one fix allowed beyond the task: when the task cannot go on without it, make the smallest fix for that defect on this branch, say so in the commit message, and still report the defect.
Answer with the pull request's link and what task stop printed.
${RULES}`,
      { label: `build:${item.target}`, phase: 'Build', schema: BUILD },
    )

  const review = (item, built) =>
    agent(
      `Review the pull request ${built.url}, built for the asdlc task '${item.target}' by another agent. Its builder said: ${JSON.stringify(built.note)}. Do not take that on trust.
${workspace(runDir)}
Check out the pull request with 'gh pr checkout'. Read the task.md, the intent's spec.md and plan.md, and the whole diff. Look for bugs, for requirements or "Done when" lines not met, for work beyond the task, and for tests or checks weakened. Run the lines of .asdlc/checks, except any that would spend money.
Change no code and push nothing. Post what you found as one 'gh pr comment' (a comment, not a review approval), then answer. A defect that is outside this pull request goes in "defects".
${RULES}`,
      { label: `review:${item.target}`, phase: 'Review', schema: REVIEW },
    )

  for (let i = 0; i < work.length; i += WIDTH) {
    await pipeline(
      work.slice(i, i + WIDTH),
      async (item) => {
        const result = await (item.kind === 'build' ? build(item) : writeDocument(item))
        if (!result) {
          skip(item.target, 'its agent died or was skipped')
          return null
        }
        defects.push(...result.defects)
        const entry = { kind: item.kind, target: item.target, status: result.status, url: result.url, note: result.note }
        if (item.kind === 'build') buildResults.push(entry)
        else documentResults.push(entry)
        if (result.url || result.status === 'waiting') {
          waiting.push({ target: item.target, why: `${item.kind}: ${result.status}. ${result.note}`, url: result.url })
        }
        return entry
      },
      async (entry, item) => {
        if (!entry || item.kind !== 'build') return entry
        if (entry.status === 'refused') return entry
        if (!entry.url) {
          skip(item.target, 'its review: the builder gave no pull request link')
          return entry
        }
        const found = await review(item, entry)
        if (!found) {
          skip(item.target, 'its review did not run')
          return entry
        }
        entry.review = { verdict: found.verdict, findings: found.findings }
        defects.push(...found.defects)
        return entry
      },
    )
  }

  if (defects.length) {
    phase('Defects')
    const result = await agent(
      `These defects were found while working in ${repo}:
${JSON.stringify(defects)}
${workspace(runDir)}
For each distinct defect that no intent on main and no intent pull request, open or closed, already covers (a closed one was turned down by the owner): load the skill asdlc:capturing-intent and follow it for that specific defect, starting with 'asdlc intent new <slug> --title "<title>" --author "asdlc-loop"'. No person is here to answer or accept, so what you do not know is an open question, and the pull request is the draft: commit, check, push, open it, and say there that nobody has seen it yet. Switch back to main before the next one. Write no spec and fix nothing.
List in "skipped" each one you did not open and why.
${RULES}`,
      { label: 'file defects', schema: FILED },
    )
    if (result) {
      filed = result
      for (const s of result.skipped) log(`No intent for ${s.slug}: ${s.why}`)
      for (const o of result.opened) waiting.push({ target: `intent/${o.slug}`, why: 'a new defect intent', url: o.url })
    } else {
      skip('defect intents', 'the agent that files them died')
    }
  }
} catch (error) {
  log(`Stopped early: ${error.message}`)
  throw error
} finally {
  phase('Cleanup')
  cleanup = await agent(
    `Free the disk space this run used. The only thing this run made is the folder '${runDir}'.
1. Check that its name starts with 'asdlc-loop-run.'. If not, remove nothing and say so.
2. List what is left inside it, and any entry of 'git -C "${root}" worktree list' whose path is inside it.
3. Remove those worktrees with 'git -C "${root}" worktree remove --force <path>', then 'rm -rf' the folder. Remove nothing outside it, whatever it looks like.
4. Return what you removed, and in "remaining" anything inside it that is still there.`,
    { label: 'cleanup', schema: CLEANED },
  )
  if (!cleanup) log(`Cleanup did not run. Remove this folder by hand: ${runDir}`)
  else if (cleanup.remaining.length) log(`Still on disk: ${cleanup.remaining.join(', ')}`)
}

return { waitingForOwner: waiting, documents: documentResults, built: buildResults, defects: filed, skipped, cleanup }
