/**
 * The shell of the progress pane: the command, the pane and the reads. It learns about
 * asdlc only by running it, and runs only commands that read.
 */
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { ProgressData, TaskSource, View } from '../types'
import {
  EMPTY_DATA,
  START_VIEW,
  candidates,
  isGitHubUnread,
  judge,
  mergeSlot,
  parseArgs,
  parseFindings,
  parseIntents,
  parseRequirements,
  parseTasks,
  reason,
  warningsIn,
} from './model'
import type { Exit, Ran } from './model'
import { pane } from './views'
import type { Actions } from './views'

const PANE = 'asdlc'
const EVERY_MS = 60_000
const STALE_MS = 20_000
const TIMEOUT_MS = 60_000

const dataAtom = atom({ plugin: 'asdlc', key: 'data' } as const, EMPTY_DATA, {
  shape: 'progress-1',
})
const viewAtom = atom({ plugin: 'asdlc', key: 'view' } as const, START_VIEW, {
  shape: 'progress-view-1',
})

// A reload starts this over, as it drops the read it stood for.
let inFlight: Promise<ProgressData> | null = null

type Found = {
  command: string | null
  /** Each command tried that did not run, with why. */
  failed: { command: string; line: string }[]
}

async function find($: EngineInterface, configured: string): Promise<Found> {
  // Looked up on every read: `/clear` changes the session id under the mod.
  const tried = candidates(
    configured,
    await $.env.get('TMPDIR'),
    await $.session.id(),
  )
  const failed: Found['failed'] = []
  for (const command of tried) {
    try {
      const ran = await $.process.run([command, '-h'], { timeoutMs: TIMEOUT_MS })
      if (ran.exitCode === 0) return { command, failed }
      failed.push({ command, line: reason(ran.stderr, `exit ${ran.exitCode}`) })
    } catch (error) {
      // It could not start, or ran too long: try the next one.
      const line = error instanceof Error ? error.message : String(error)
      failed.push({ command, line })
    }
  }
  return { command: null, failed }
}

async function run<T>(
  $: EngineInterface,
  argv: string[],
  parse: (stdout: string) => T[],
): Promise<{ ran: Ran<T>; stderr: string }> {
  let exit: Exit & { stderr: string }
  try {
    exit = await $.process.run(argv, { timeoutMs: TIMEOUT_MS })
  } catch (error) {
    const line = error instanceof Error ? error.message : String(error)
    return { ran: { kind: 'failed', line }, stderr: '' }
  }
  return { ran: judge(exit, parse), stderr: exit.stderr }
}

/** The top of the git repository a folder is in; null when git says none. */
async function topOf($: EngineInterface, folder: string): Promise<string | null> {
  try {
    const ran = await $.process.run(['git', 'rev-parse', '--show-toplevel'], {
      cwd: folder,
      timeoutMs: TIMEOUT_MS,
    })
    return ran.exitCode === 0 ? ran.stdout.trim() || null : null
  } catch {
    return null
  }
}

/** The branch a folder is on, `HEAD` when detached; null when git says none. */
async function branchOf($: EngineInterface, folder: string): Promise<string | null> {
  try {
    const ran = await $.process.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], {
      cwd: folder,
      timeoutMs: TIMEOUT_MS,
    })
    return ran.exitCode === 0 ? ran.stdout.trim() || null : null
  } catch {
    return null
  }
}

/** The ref asdlc reads tasks from, asked of git as asdlc asks it. */
async function sourceOf(
  $: EngineInterface,
  folder: string,
): Promise<TaskSource | null> {
  try {
    for (const ref of ['origin/main', 'main'] as const) {
      const ran = await $.process.run(
        ['git', 'rev-parse', '--verify', '--quiet', ref],
        { cwd: folder, timeoutMs: TIMEOUT_MS },
      )
      if (ran.exitCode === 0) return ref
    }
    return 'files'
  } catch {
    return null
  }
}

async function readAll($: EngineInterface, command: string, folder: string) {
  const at = ['--root', folder]
  // `task list` first and alone: it fetches, and the rest read after it.
  const tasks = await run(
    $,
    [command, 'task', 'list', '--json', '-v', ...at],
    parseTasks,
  )
  const [intents, requirements, findings] = await Promise.all([
    run($, [command, 'intent', 'list', '--json', ...at], parseIntents),
    run(
      $,
      [command, 'requirement', 'list', '--all', '--json', ...at],
      parseRequirements,
    ),
    run($, [command, 'document', 'check', '--json', ...at], parseFindings),
  ])
  const all = [tasks, intents, requirements, findings]
  const isBare =
    all.some(one => one.ran.kind === 'rows') &&
    all.every(one => one.ran.kind !== 'rows' || one.ran.rows.length === 0)
  return { tasks, intents, requirements, findings, all, isBare, folder }
}

async function readProgress(
  $: EngineInterface,
  configured: string,
): Promise<ProgressData> {
  // `isLoading` is written first: an open card waits on it.
  await update($, dataAtom, data => ({ ...data, isLoading: true }))
  const triedAt = await $.clock.now()
  await update($, dataAtom, data => ({ ...data, triedAt }))
  const { command, failed } = await find($, configured)
  if (command === null) {
    return update($, dataAtom, data => ({
      ...data,
      isLoading: false,
      fatal: [
        'No asdlc command ran.',
        ...failed.map(one => `${one.command}: ${one.line}`),
        'Set the plugin\'s "command" option if asdlc is somewhere else.',
      ],
    }))
  }

  const root = await $.session.root()
  let answers = await readAll($, command, root)
  // Below the top of a repository every list is empty: ask again at the top.
  // A folder with its own `intent/` answers first, so it is left as asked.
  if (answers.isBare) {
    const top = await topOf($, root)
    if (top !== null && top !== root) answers = await readAll($, command, top)
  }
  const { tasks, intents, requirements, findings, all, folder } = answers
  const lost = all.find(one => one.ran.kind === 'no-repository')?.ran
  const tasksFrom = await sourceOf($, folder)
  const branch = await branchOf($, folder)
  const skipped =
    failed.find(one => one.command === configured.trim()) ?? null
  const now = await $.clock.now()

  return update($, dataAtom, (before: ProgressData): ProgressData => {
    if (lost?.kind === 'no-repository') {
      return {
        ...before,
        isLoading: false,
        fatal: ['No repository or no main here.', lost.line],
      }
    }
    return {
      tasks: mergeSlot(before.tasks, tasks.ran, now),
      intents: mergeSlot(before.intents, intents.ran, now),
      requirements: mergeSlot(before.requirements, requirements.ran, now),
      findings: mergeSlot(before.findings, findings.ran, now),
      warnings: warningsIn([intents, requirements, findings].map(one => one.stderr)),
      // These say how far to trust the task rows, so they go where the rows go.
      ...(tasks.ran.kind === 'rows'
        ? {
            taskWarnings: warningsIn([tasks.stderr]),
            isGitHubUnread: isGitHubUnread(tasks.stderr),
            tasksFrom,
          }
        : {
            taskWarnings: before.taskWarnings,
            isGitHubUnread: before.isGitHubUnread,
            tasksFrom: before.tasksFrom,
          }),
      triedAt: before.triedAt,
      folder,
      branch,
      skipped,
      fatal: null,
      at: all.some(one => one.ran.kind === 'rows') ? now : before.at,
      isLoading: false,
    }
  })
}

/**
 * Read everything, or wait for the read already under way, and give what was
 * written. A caller must not `read` the state instead: every get in one dispatch
 * reads one moment, so one that joined another's read would see the old data.
 */
function refresh($: EngineInterface, configured: string): Promise<ProgressData> {
  inFlight ??= readProgress($, configured)
    .catch(error => {
      $.ui.toast(`asdlc: refresh failed: ${String(error)}`)
      return update($, dataAtom, data => ({ ...data, isLoading: false }))
    })
    .finally(() => {
      inFlight = null
    })
  return inFlight
}

const isUp = async ($: EngineInterface): Promise<boolean> =>
  (await $.ui.panes()).some(one => one.id === PANE && one.isPlaced)

const see = ($: EngineInterface, change: (view: View) => Partial<View>) =>
  update($, viewAtom, view => ({ ...view, message: null, ...change(view) })).then(
    () => undefined,
  )

/** A new screen is read from its top: the pane keeps its offset otherwise. */
const toTop = ($: EngineInterface) =>
  $.ui.scroll({ in: PANE, to: 'start' }).then(
    () => undefined,
    // Where nothing can move the window, the screen still changes.
    () => undefined,
  )

const actions = ($: EngineInterface, configured: string): Actions => ({
  refresh: () => refresh($, configured).then(() => undefined),
  toggle: () =>
    see($, view => ({
      screen: view.screen === 'work' ? 'intents' : 'work',
      card: null,
      isUnfolded: false,
    })).then(() => toTop($)),
  back: () =>
    see($, view => ({ screen: view.from, card: null })).then(() => toTop($)),
  unfold: () =>
    see($, view =>
      view.screen === 'card'
        ? { isCardUnfolded: !view.isCardUnfolded }
        : { isUnfolded: !view.isUnfolded },
    ),
  open: card =>
    see($, view => ({
      screen: 'card',
      card,
      from: view.screen === 'card' ? view.from : view.screen,
      isCardUnfolded: false,
    })).then(() => toTop($)),
  copy: async (text, surface) => {
    const copied = await $.ui.copy({ text, surface })
    await see($, () => ({
      message: copied.isCopied ? `Copied: ${text}` : `Could not copy. ${text}`,
    }))
  },
})

export const register: Register = (on, options) => {
  const configured = typeof options.command === 'string' ? options.command : ''

  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'asdlc',
      description: 'asdlc progress: /asdlc [full] [intent]',
      // It is for watching a turn, so it opens while one runs.
      immediate: true,
    })
    $.clock.every(EVERY_MS, () => {
      void isUp($).then(up => (up ? refresh($, configured) : undefined))
    })
    // A reload keeps the pane up and drops any read it had under way.
    if (await isUp($)) void refresh($, configured)
    return next(e)
  })

  on('command.run', { command: 'asdlc' }, async ($, e) => {
    const { isFull, slug } = parseArgs(e.args)
    const opened = await $.ui.open({
      id: PANE,
      title: 'asdlc',
      focus: true,
      closeOnEscape: true,
      ...(isFull ? { placement: 'full' as const } : {}),
    })
    if (!opened.isPlaced) {
      return { text: `asdlc progress could not be shown: ${opened.reason}` }
    }
    // Nothing here waits for a read: the card draws itself when the rows come.
    void refresh($, configured)
    await see($, () =>
      slug === null
        ? START_VIEW
        : { ...START_VIEW, screen: 'card', card: `intent:${slug}` },
    )
    await toTop($)
    return {}
  })

  on('turn.complete', async ($, e, next) => {
    // A subagent's turn ends are many, and the main turn's end covers them.
    if (e.agentId === undefined && (await isUp($))) {
      // By the last try, so that reads which fail are not repeated at once.
      const { triedAt } = await read($, dataAtom)
      if (triedAt === null || (await $.clock.now()) - triedAt > STALE_MS) {
        void refresh($, configured)
      }
    }
    return next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const screen = {
      data: await read($, dataAtom),
      view: await read($, viewAtom),
      columns: e.props.bodyColumns,
    }
    return pane($.ui.resolve(e), screen, actions($, configured))
  })
}
