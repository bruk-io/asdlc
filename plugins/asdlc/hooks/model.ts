/**
 * Everything the progress pane decides, as functions from data to data: reading what
 * asdlc printed, sorting work into columns and saying what comes next. Nothing
 * here runs a command, touches the engine or draws.
 */
import type {
  ProgressData,
  Finding,
  Intent,
  Part,
  Requirement,
  Slot,
  Stage,
  Task,
  TaskState,
  View,
} from '../types'

export const WIDE_COLUMNS = 100

const STAGES: readonly Stage[] = ['intent', 'spec', 'plan', 'tasks', 'built', 'closed']
const STATES: readonly TaskState[] = [
  'waiting',
  'ready',
  'claimed',
  'in review',
  'done',
  'closed',
]

const emptySlot = <T>(): Slot<T> => ({ rows: [], at: null, error: null })

export const EMPTY_DATA: ProgressData = {
  tasks: emptySlot(),
  intents: emptySlot(),
  requirements: emptySlot(),
  findings: emptySlot(),
  warnings: [],
  taskWarnings: [],
  isGitHubUnread: false,
  tasksFrom: null,
  triedAt: null,
  folder: null,
  branch: null,
  skipped: null,
  fatal: null,
  at: null,
  isLoading: false,
}

export const START_VIEW: View = {
  screen: 'work',
  card: null,
  from: 'work',
  isUnfolded: false,
  isCardUnfolded: false,
  message: null,
}

// Reading what asdlc printed.

type Row = Record<string, unknown>

function rowsOf(stdout: string): Row[] {
  let value: unknown
  try {
    value = JSON.parse(stdout)
  } catch {
    throw new Error('did not print JSON')
  }
  if (!Array.isArray(value)) throw new Error('did not print a JSON list')
  return value.map(row => {
    if (typeof row !== 'object' || row === null) {
      throw new Error('printed a list of something other than records')
    }
    return row as Row
  })
}

function text(row: Row, field: string): string {
  const value = row[field]
  if (typeof value !== 'string') throw new Error(`printed a record with no ${field}`)
  return value
}

const optional = (row: Row, field: string): string | null => {
  const value = row[field]
  return typeof value === 'string' && value !== '' ? value : null
}

const strings = (row: Row, field: string): string[] => {
  const value = row[field]
  return Array.isArray(value) ? value.filter(one => typeof one === 'string') : []
}

function oneOf<T extends string>(row: Row, field: string, allowed: readonly T[]): T {
  const value = text(row, field)
  const found = allowed.find(one => one === value)
  if (found === undefined) throw new Error(`printed an unknown ${field}: ${value}`)
  return found
}

export const parseTasks = (stdout: string): Task[] =>
  rowsOf(stdout).map(row => ({
    id: text(row, 'id'),
    title: text(row, 'title'),
    state: oneOf(row, 'state', STATES),
    step: String(row.step ?? ''),
    size: String(row.size ?? ''),
    branch: text(row, 'branch'),
    pull_request: optional(row, 'pull_request'),
    own_plan: row.own_plan === true,
    delivers: strings(row, 'delivers'),
    depends: strings(row, 'depends'),
  }))

export const parseIntents = (stdout: string): Intent[] =>
  rowsOf(stdout).map(row => ({
    slug: text(row, 'slug'),
    title: text(row, 'title'),
    parent: optional(row, 'parent'),
    stage: oneOf(row, 'stage', STAGES),
  }))

export const parseRequirements = (stdout: string): Requirement[] =>
  rowsOf(stdout).map(row => ({
    id: text(row, 'id'),
    title: text(row, 'title'),
    standing: text(row, 'standing'),
    progress: text(row, 'progress'),
  }))

export const parseFindings = (stdout: string): Finding[] =>
  rowsOf(stdout).map(row => ({
    path: text(row, 'path'),
    rule: text(row, 'rule'),
    message: text(row, 'message'),
  }))

/** What one asdlc command came to. */
export type Ran<T> =
  | { kind: 'rows'; rows: T[] }
  | { kind: 'failed'; line: string }
  | { kind: 'no-repository'; line: string }

export type Exit = {
  exitCode: number
  stdout: string
  stderr: string
  isStdoutTruncated: boolean
}

const lines = (output: string): string[] =>
  output
    .split('\n')
    .map(line => line.trim())
    .filter(line => line !== '')

export const reason = (stderr: string, fallback: string): string => {
  const all = lines(stderr)
  return all.find(line => line.startsWith('Error:')) ?? all.at(-1) ?? fallback
}

/** Judge an exit: status 1 means "found something" and still prints its list. */
export function judge<T>(ran: Exit, parse: (stdout: string) => T[]): Ran<T> {
  const { exitCode, stdout, stderr } = ran
  if (exitCode === 4) {
    return { kind: 'no-repository', line: reason(stderr, 'exit 4') }
  }
  const isFound = exitCode === 1 && stdout.trim().startsWith('[')
  if (exitCode !== 0 && !isFound) {
    return { kind: 'failed', line: reason(stderr, `exit ${exitCode}`) }
  }
  if (ran.isStdoutTruncated) {
    return { kind: 'failed', line: 'printed more than the engine keeps' }
  }
  // A command with nothing to report may print nothing at all.
  if (stdout.trim() === '') return { kind: 'rows', rows: [] }
  try {
    return { kind: 'rows', rows: parse(stdout) }
  } catch (error) {
    return {
      kind: 'failed',
      line: error instanceof Error ? error.message : String(error),
    }
  }
}

/** The `Warning:` lines of every command's stderr, each said once. */
export const warningsIn = (stderrs: readonly string[]): string[] => [
  ...new Set(stderrs.flatMap(lines).filter(line => line.startsWith('Warning:'))),
]

export const isGitHubUnread = (stderr: string): boolean =>
  stderr.includes('listed no pull requests')

/** Keep what was read before for a part whose read failed. */
export function mergeSlot<T>(before: Slot<T>, ran: Ran<T>, now: number): Slot<T> {
  return ran.kind === 'rows'
    ? { rows: ran.rows, at: now, error: null }
    : { ...before, error: ran.line }
}

// Finding asdlc.

/** The commands to try, in order: the option, the session's copy, then PATH. */
export function candidates(
  configured: string,
  tmpdir: string | undefined,
  sessionId: string,
): string[] {
  // As `plugins/asdlc/scripts/install` places it: `${TMPDIR:-/tmp}`.
  const temp = (tmpdir || '/tmp').replace(/\/+$/, '')
  const copy = `${temp}/asdlc-${sessionId}/bin/asdlc`
  return [...new Set([configured.trim(), copy, 'asdlc'].filter(Boolean))]
}

export function parseArgs(args: string): { isFull: boolean; slug: string | null } {
  const words = args.split(/\s+/).filter(Boolean)
  return {
    isFull: words.includes('full'),
    slug: words.find(word => word !== 'full') ?? null,
  }
}

// Words.

export const fit = (value: string, width: number): string =>
  value.length <= width ? value : `${value.slice(0, Math.max(0, width - 1))}~`

export function clock(at: number): string {
  const date = new Date(at)
  const two = (n: number) => String(n).padStart(2, '0')
  return `${two(date.getHours())}:${two(date.getMinutes())}`
}

/** A slug over several lines, broken after hyphens where it can be. */
export function wrapName(name: string, width: number): string[] {
  const lines: string[] = []
  let line = ''
  for (const part of name.split(/(?<=-)/)) {
    if (line !== '' && line.length + part.length > width) {
      lines.push(line)
      line = ''
    }
    line += part
    while (line.length > width) {
      lines.push(line.slice(0, width))
      line = line.slice(width)
    }
  }
  return line === '' ? lines : [...lines, line]
}

export const slugOf = (taskId: string): string => taskId.split('/')[0] ?? taskId

/** `measuring-asdlc/08-first-suite` as `measuring-asdlc/08`. */
export const shortId = (taskId: string): string =>
  taskId.replace(/^([^/]+\/\d+)-.*$/, '$1')

export const prNumber = (url: string): string => {
  const found = /\/pull\/(\d+)/.exec(url)
  return found ? `#${found[1]}` : url
}

const plural = (count: number, word: string): string =>
  `${count} ${word}${count === 1 ? '' : 's'}`

/** The name of the main that tasks are read from. */
const mainOf = (data: ProgressData): string =>
  data.tasksFrom === 'main' ? 'main' : 'origin/main'

const missing = (data: ProgressData, stage: Stage): string =>
  ({
    intent: 'needs a spec',
    spec: 'needs a plan',
    plan: 'needs tasks',
    tasks: `tasks not on ${mainOf(data)}`,
    built: '',
    closed: '',
  })[stage]

export function requirementsOf(data: ProgressData, slug: string): Requirement[] {
  return data.requirements.rows.filter(
    one => one.standing === 'in force' && one.id.startsWith(`${slug}.`),
  )
}

export function built(data: ProgressData, slug: string): { built: number; total: number } {
  const all = requirementsOf(data, slug)
  return {
    built: all.filter(one => one.progress === 'built').length,
    total: all.length,
  }
}

const tasksOf = (data: ProgressData, slug: string): Task[] =>
  data.tasks.rows.filter(task => slugOf(task.id) === slug)

const unfinished = (data: ProgressData, task: Task): string[] =>
  task.depends.filter(
    id => data.tasks.rows.find(other => other.id === id)?.state !== 'done',
  )

/** Whether nothing more will happen to it: built, or closed. */
export const isOver = (intent: Intent): boolean =>
  intent.stage === 'built' || intent.stage === 'closed'

/** Whether nothing more will happen to the task: merged, or its intent closed. */
export const isSettled = (task: { state: TaskState }): boolean =>
  task.state === 'done' || task.state === 'closed'

/**
 * The intents, staged by the task rows where those say more. `intent list`
 * reads the checkout, and the rows are those on main: a closed task there means
 * `closed`, an open one `tasks`, and any task there `tasks` at least.
 */
export const intentsOf = (data: ProgressData): Intent[] => [
  ...data.intents.rows.map((intent): Intent => {
    const stage = stageOf(intent.stage, tasksOf(data, intent.slug))
    return stage === intent.stage ? intent : { ...intent, stage }
  }),
  ...elsewhere(data),
]

function stageOf(listed: Stage, tasks: readonly Task[]): Stage {
  if (tasks.some(task => task.state === 'closed')) return 'closed'
  if (tasks.some(task => task.state !== 'done')) return 'tasks'
  // A checkout on the branch that closes it is ahead of main only for open tasks.
  if (tasks.length === 0 || listed === 'closed') return listed
  return listed === 'built' ? 'built' : 'tasks'
}

/**
 * The intents that task rows name and `intent list` does not: they are on main
 * and not in this checkout. No command reads their documents from here, so the
 * task rows are all that is known of them. None while the list is unread.
 */
const elsewhere = (data: ProgressData): Intent[] =>
  data.intents.at === null
    ? []
    : [...new Set(data.tasks.rows.map(task => slugOf(task.id)))]
        .filter(slug => !data.intents.rows.some(intent => intent.slug === slug))
        .map(slug => ({
          slug,
          title: 'not in this checkout',
          parent: null,
          stage: stageOf('tasks', tasksOf(data, slug)),
          isElsewhere: true,
        }))

/** Intents with every task on main done that the checkout does not call built. */
const doneOnlyOnMain = (data: ProgressData): string[] =>
  intentsOf(data)
    .filter(intent => {
      const tasks = tasksOf(data, intent.slug)
      // The checkout's own stage: `intentsOf` moves a plan with rows to tasks.
      const stage = data.intents.rows.find(one => one.slug === intent.slug)?.stage
      return (
        stage !== 'built' &&
        stage !== 'closed' &&
        tasks.length > 0 &&
        tasks.every(task => task.state === 'done')
      )
    })
    .map(intent => intent.slug)

/**
 * Whether every read came back empty. asdlc answers so outside a repository,
 * without a main and below the top, so it is no proof of an empty project.
 */
export const isNothingFound = (data: ProgressData): boolean =>
  [data.tasks, data.intents, data.requirements].every(
    slot => slot.at !== null && slot.rows.length === 0,
  ) && data.findings.rows.length === 0

// The work, in columns.

export type ColumnId = 'needs' | 'ready' | 'claimed' | 'review' | 'done'

export type Card = {
  key: string
  name: string
  /** What the card says about itself: its state, pull request, what is missing. */
  note: string
  /** Empty where the card is drawn without one. */
  title: string
  hotkey: string | null
}

export type Column = {
  id: ColumnId
  heading: string
  /** Null where it is not known. */
  count: number | null
  /** Why it is not known. */
  unknown: string | null
  cards: Card[]
  /** Lines for what is counted or folded away and not drawn. */
  folded: string[]
}

const taskCard = (data: ProgressData, task: Task): Card => {
  const pr = task.pull_request ? `PR ${prNumber(task.pull_request)}` : null
  const delivers = task.delivers.join(' ')
  const after = unfinished(data, task)
    .map(id => /\/(\d+)/.exec(id)?.[1] ?? id)
    .join(', ')
  const notes: Record<TaskState, (string | null)[]> = {
    ready: [`size ${task.size}`, `step ${task.step}`],
    waiting: ['waiting', after ? `after ${after}` : null],
    closed: ['closed'],
    claimed: [
      'claimed',
      pr ?? (data.isGitHubUnread ? 'PR unknown' : 'no PR'),
      delivers,
    ],
    'in review': ['in review', pr, delivers],
    done: ['done'],
  }
  return {
    key: `task:${task.id}`,
    name: shortId(task.id),
    note: notes[task.state].filter(Boolean).join('  '),
    title: task.title,
    hotkey: null,
  }
}

const intentCard = (data: ProgressData, intent: Intent): Card => {
  const reqs = built(data, intent.slug)
  const count =
    data.requirements.at === null
      ? '  reqs ?'
      : reqs.total
        ? `  reqs ${reqs.built}/${reqs.total}`
        : ''
  return {
    key: `intent:${intent.slug}`,
    name: intent.slug,
    note:
      intent.stage === 'closed'
        ? 'closed'
        : intent.stage === 'built'
          ? ''
          : `${missing(data, intent.stage)}${count}`,
    // A backlog card stays short: the title is on the card it opens.
    title: '',
    hotkey: null,
  }
}

/**
 * Intents waiting on a document: not built, and with no task rows to show. One
 * at `tasks` is only known to have none once the task list has been read.
 */
export const needingDocument = (data: ProgressData): Intent[] =>
  intentsOf(data).filter(
    intent =>
      !isOver(intent) &&
      (intent.stage !== 'tasks' ||
        (data.tasks.at !== null && tasksOf(data, intent.slug).length === 0)),
  )

/** The done tasks, and how far along each intent with tasks still open is. */
function progressLines(data: ProgressData): string[] {
  if (data.tasks.at === null) return ['tasks not read']
  const done = data.tasks.rows.filter(task => task.state === 'done').length
  const closed = data.tasks.rows.filter(task => task.state === 'closed').length
  const closedSlugs = new Set(
    intentsOf(data)
      .filter(intent => intent.stage === 'closed')
      .map(intent => intent.slug),
  )
  const active = [...new Set(data.tasks.rows.map(task => slugOf(task.id)))].filter(
    slug => !closedSlugs.has(slug),
  )
  return [
    ...(done ? [plural(done, 'done task')] : []),
    ...(closed ? [plural(closed, 'closed task')] : []),
    ...active.flatMap(slug => {
      const all = tasksOf(data, slug)
      const finished = all.filter(task => task.state === 'done').length
      return finished && finished < all.length
        ? [`${slug}: ${finished} of ${all.length} tasks done`]
        : []
    }),
    ...doneOnlyOnMain(data).map(
      slug =>
        `${slug}: every task on ${mainOf(data)} is done, ` +
        'but this checkout does not show it built',
    ),
  ]
}

const WIDE_ORDER: readonly ColumnId[] = ['needs', 'ready', 'claimed', 'review', 'done']
const NARROW_ORDER: readonly ColumnId[] = ['review', 'ready', 'claimed', 'needs', 'done']

/** Give cards the digits 1-9 in the order they are drawn. */
function numbered(columns: Column[]): Column[] {
  let next = 1
  return columns.map(column => ({
    ...column,
    cards: column.cards.map(card => ({
      ...card,
      hotkey: next <= 9 ? String(next++) : null,
    })),
  }))
}

/**
 * The columns in drawn order. Wide keeps all five; narrow orders them by who
 * has to act and leaves the empty ones out.
 */
export function layout(
  data: ProgressData,
  isWide: boolean,
  isUnfolded: boolean,
): Column[] {
  const inState = (state: TaskState) =>
    data.tasks.rows.filter(task => task.state === state)
  const cards = (state: TaskState) => inState(state).map(t => taskCard(data, t))

  const waiting = inState('waiting')
  // Five columns are too narrow for the titles of work nobody can start yet.
  const later = cards('waiting').map(card =>
    isWide ? { ...card, title: '' } : card,
  )
  const ready = cards('ready')
  const needs = needingDocument(data).map(one => intentCard(data, one))
  const builtIntents = intentsOf(data).filter(one => one.stage === 'built')
  const closedIntents = intentsOf(data).filter(one => one.stage === 'closed')
  const noTasks = data.tasks.at === null ? 'not read' : null
  const noIntents = data.intents.at === null ? 'not read' : null

  const column = (
    id: ColumnId,
    heading: string,
    count: number,
    unknown: string | null,
    shown: Card[],
    folded: string[] = [],
  ): Column => ({
    id,
    heading,
    count: unknown === null ? count : null,
    unknown,
    cards: shown,
    folded,
  })

  const columns: Record<ColumnId, Column> = {
    needs: column('needs', 'NEEDS DOC', needs.length, noIntents, needs),
    ready: column(
      'ready',
      'READY',
      ready.length,
      noTasks,
      isUnfolded ? [...ready, ...later] : ready,
      !isUnfolded && waiting.length ? [`+ ${waiting.length} waiting`] : [],
    ),
    claimed: column(
      'claimed',
      'CLAIMED',
      inState('claimed').length,
      noTasks,
      cards('claimed'),
    ),
    review: column(
      'review',
      'IN REVIEW',
      inState('in review').length,
      noTasks ?? (data.isGitHubUnread ? 'GitHub not read' : null),
      cards('in review'),
    ),
    done: column(
      'done',
      'DONE',
      builtIntents.length,
      null,
      isUnfolded
        ? [...builtIntents, ...closedIntents].map(one => intentCard(data, one))
        : [],
      [
        ...progressLines(data),
        ...(noIntents ? ['intents not read'] : []),
        ...(builtIntents.length
          ? [plural(builtIntents.length, 'built intent')]
          : []),
        ...(closedIntents.length
          ? [plural(closedIntents.length, 'closed intent')]
          : []),
      ],
    ),
  }

  const order = isWide ? WIDE_ORDER : NARROW_ORDER
  return numbered(
    order
      .map(id => columns[id])
          .filter(
        column =>
          isWide ||
          column.cards.length > 0 ||
          column.folded.length > 0 ||
          column.unknown !== null,
      ),
  )
}

/** Whether anything is folded away for `d` to unfold. */
export const hasFolded = (data: ProgressData): boolean =>
  data.tasks.rows.some(task => task.state === 'waiting') ||
  intentsOf(data).some(isOver)

export function summary(data: ProgressData): string {
  if (isNothingFound(data)) {
    return `No asdlc documents found in ${data.folder ?? 'the session folder'}.`
  }
  if (data.tasks.at === null) return 'needs you: unknown, the task list was not read'
  const count = (state: TaskState) =>
    data.tasks.rows.filter(task => task.state === state).length
  const review = data.isGitHubUnread ? null : count('in review')
  const ready = count('ready')
  const documents =
    data.intents.at === null ? null : needingDocument(data).length
  if (review === 0 && ready === 0 && documents === 0) {
    return `Nothing needs you. ${count('claimed')} claimed, ${count('waiting')} waiting.`
  }
  const yours = `needs you: ${
    review === null ? 'review count unknown' : `${review} to review`
  }, ${ready} to start.`
  // Not all of this waits on the person, and a document may be in an open PR.
  const backlog =
    documents === null
      ? ' Intents without tasks: unknown.'
      : documents
        ? ` ${plural(documents, 'intent')} without tasks (open document PRs not seen).`
        : ''
  return `${yours}${backlog}`
}

const COMMANDS: Record<Part, string> = {
  tasks: 'task list',
  intents: 'intent list',
  requirements: 'requirement list',
  findings: 'document check',
}

/**
 * That the checkout is not on main, in one line, with what matters first: the
 * line is cut where the pane is narrow. Null on main, or where git did not say.
 */
export const offMain = ({ branch }: ProgressData): string | null =>
  branch === null || branch === 'main'
    ? null
    : `! Not on main: ${branch === 'HEAD' ? 'detached HEAD' : branch}`

/** What else the person should know before believing what is shown. */
export function banners(data: ProgressData): string[] {
  const failed = (Object.keys(COMMANDS) as Part[]).flatMap(part => {
    const { error, at } = data[part]
    if (error === null) return []
    const kept = at === null ? '' : ` Showing data from ${clock(at)}.`
    return [`! ${COMMANDS[part]} failed: ${error.replace(/\.$/, '')}.${kept}`]
  })

  const found = data.findings.rows
  const findings = found.length
    ? [
        `! ${plural(found.length, 'document finding')}`,
        ...found.slice(0, 3).map(one => `  ${one.path}  ${one.rule}: ${one.message}`),
        ...(found.length > 3 ? [`  + ${found.length - 3} more`] : []),
      ]
    : []

  // `task list` reads main and the other reads the checkout, so only theirs
  // repeat the findings listed above.
  const onMain = data.taskWarnings.map(line => {
    const count = /(\d+) finding\(s\) in the documents/.exec(line)?.[1]
    return count === undefined || data.tasksFrom === 'files'
      ? line
      : `Warning: ${count} finding(s) in the documents on ${mainOf(data)}, ` +
          'so the task states may be wrong'
  })
  const local = data.warnings.filter(
    line => !(found.length && line.includes('finding(s) in the documents')),
  )
  const warnings = [...new Set([...onMain, ...local])]

  const { skipped } = data
  return [
    ...(skipped
      ? [
          `! The configured command ${skipped.command} did not run ` +
            `(${skipped.line.replace(/\.$/, '')}), so another asdlc answered`,
        ]
      : []),
    ...failed,
    ...(data.tasksFrom === 'files'
      ? [
          '! No main branch: asdlc read the working files, so task states ' +
            'ignore branches, pull requests and merges',
        ]
      : []),
    ...findings,
    ...warnings.map(line => `! ${line}`),
    ...(data.isGitHubUnread
      ? ['! GitHub not read: no task shows as in review']
      : []),
  ]
}

// The intents view.

export type IntentRow = {
  key: string
  slug: string
  stage: Stage
  title: string
  parent: string | null
  /** A text bar and count, or `-` where there are no tasks. */
  tasks: string
  requirements: string
  hotkey: string | null
}

export function bar(done: number, total: number, width = 8): string {
  const filled = Math.floor((done / total) * width)
  return `[${'#'.repeat(filled)}${'-'.repeat(width - filled)}]`
}

const ROW_ORDER: readonly Stage[] = [
  'tasks',
  'plan',
  'spec',
  'intent',
  'built',
  'closed',
]

/**
 * Intents nearest to built first, then the closed, with all but one of the built
 * and closed folded away.
 */
export function intentRows(
  data: ProgressData,
  isUnfolded: boolean,
): { rows: IntentRow[]; folded: number; foldedAs: string } {
  const sorted = intentsOf(data).sort(
    (a, b) => ROW_ORDER.indexOf(a.stage) - ROW_ORDER.indexOf(b.stage),
  )
  const open = sorted.filter(intent => !isOver(intent)).length
  const shown = isUnfolded ? sorted : sorted.slice(0, open + 1)
  return {
    folded: sorted.length - shown.length,
    foldedAs: [
      ...new Set(sorted.slice(shown.length).map(intent => intent.stage)),
    ].join(' or '),
    rows: shown.map((intent, index) => {
      const tasks = tasksOf(data, intent.slug)
      const done = tasks.filter(task => task.state === 'done').length
      const reqs = built(data, intent.slug)
      return {
        key: `intent:${intent.slug}`,
        slug: intent.slug,
        stage: intent.stage,
        title: intent.title,
        parent: intent.parent,
        tasks:
          data.tasks.at === null
            ? '?'
            : tasks.length
              ? `${bar(done, tasks.length)} ${done}/${tasks.length}`
              : '-',
        requirements:
          data.requirements.at === null || intent.isElsewhere
            ? '?'
            : reqs.total
              ? `${reqs.built}/${reqs.total}`
              : '-',
        hotkey: index < 9 ? String(index + 1) : null,
      }
    }),
  }
}

// One card.

export type Delivered = { id: string; progress: string; title: string }

export type Detail =
  | {
      kind: 'task'
      task: Task
      after: { state: string; name: string }[]
      delivers: Delivered[]
    }
  | {
      kind: 'intent'
      intent: Intent
      next: string
      /** Null where the list was not read. */
      tasks: { name: string; state: TaskState }[] | null
      requirements: Delivered[] | null
    }

const NEXT_STEP: Record<Exclude<Stage, 'tasks'>, string> = {
  intent: 'write the spec',
  spec: 'write the plan',
  plan: 'write the tasks',
  built: 'nothing, it is built',
  closed: 'nothing, it is closed',
}

/** The same rows, with those that are over moved to the end. */
const lastIf = <T>(rows: T[], isOver: (row: T) => boolean): T[] => [
  ...rows.filter(row => !isOver(row)),
  ...rows.filter(isOver),
]

export function detail(data: ProgressData, key: string): Detail | null {
  const task = data.tasks.rows.find(one => `task:${one.id}` === key)
  if (task) {
    const slug = slugOf(task.id)
    return {
      kind: 'task',
      task,
      // A waiting task lists only what still holds it up.
      after: (task.state === 'waiting' ? unfinished(data, task) : task.depends).map(
        id => ({
          state: data.tasks.rows.find(one => one.id === id)?.state ?? 'unknown',
          name: id.slice(id.indexOf('/') + 1),
        }),
      ),
      delivers: task.delivers.map(short => {
        // A dotted ref names another intent's requirement already.
        const id = short.includes('.') ? short : `${slug}.${short}`
        const found = data.requirements.rows.find(one => one.id === id)
        return {
          id: short,
          progress: found?.progress ?? 'unknown',
          title: found?.title ?? '',
        }
      }),
    }
  }
  const intent = intentsOf(data).find(one => `intent:${one.slug}` === key)
  if (!intent) return null
  const tasks = tasksOf(data, intent.slug)
  return {
    kind: 'intent',
    intent,
    next: nextFor(data, intent, tasks),
    tasks:
      data.tasks.at === null
        ? null
        : lastIf(tasks, isSettled).map(one => ({
            name: one.id.slice(one.id.indexOf('/') + 1),
            state: one.state,
          })),
    requirements:
      data.requirements.at === null || intent.isElsewhere
        ? null
        : lastIf(
            requirementsOf(data, intent.slug),
            one => one.progress === 'built',
          ).map(one => ({
            id: one.id.slice(one.id.lastIndexOf('.') + 1),
            progress: one.progress,
            title: one.title,
          })),
  }
}

function nextFor(data: ProgressData, intent: Intent, tasks: Task[]): string {
  if (intent.stage !== 'tasks') return NEXT_STEP[intent.stage]
  if (tasks.length) {
    return tasks.every(task => task.state === 'done')
      ? 'nothing, every task is done'
      : 'build the open tasks'
  }
  return data.tasks.at === null
    ? 'unknown, the task list was not read'
    : `merge the tasks into ${mainOf(data)}`
}

const SKILLS: Partial<Record<Stage, string>> = {
  intent: '/asdlc:generating-a-spec',
  spec: '/asdlc:generating-a-plan',
  plan: '/asdlc:generating-tasks',
}

/** What `y` puts on the clipboard for a card, and what to call it. */
export function copyFor(found: Detail): { label: string; text: string } | null {
  if (found.kind === 'intent') {
    const skill = SKILLS[found.intent.stage]
    return skill
      ? { label: 'next command', text: `${skill} ${found.intent.slug}` }
      : null
  }
  const { task } = found
  if (task.state === 'ready') {
    return { label: 'start command', text: `asdlc task start ${task.id}` }
  }
  if (task.state === 'claimed' || task.state === 'in review') {
    return task.pull_request
      ? { label: 'PR link', text: task.pull_request }
      : { label: 'branch', text: task.branch }
  }
  return null
}
