import { describe, expect, mock, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'

import { INTENTS, PR, REQUIREMENTS, TASKS } from './fixtures'

const SURFACES = ['terminal', 'desktop', 'vscode', 'mobile'] as const
const COPY = '/tmp/x/asdlc-sid/bin/asdlc'

const pane = (bodyColumns: number) =>
  ({
    plugin: 'asdlc',
    component: 'Pane',
    requestId: 'asdlc',
    props: {
      title: 'asdlc',
      isFocused: true,
      bodyColumns,
      placement: 'dock',
      scroll: { offset: 0, bodyRows: 40 },
      view: {},
    },
  }) as const

type Answer = { exitCode?: number; stdout?: unknown; stderr?: string }

type World = {
  /** What each command answers, by `noun verb`. */
  answers: Record<string, Answer>
  /** The asdlc path that runs; anything else cannot start. */
  runs: string
  ran: string[]
  copied: string[]
  isPlaced: boolean
  isUp: boolean
  /** The session's project root, and git's top of it. */
  root: string
  top: string
  /** The folder whose documents answer; elsewhere every list is empty. */
  documentsAt: string
  tmpdir: string | undefined
  /** The branch of the checkout. */
  branch: string
  /** The stderr of each command that starts and then fails, by path. */
  broken: Record<string, string>
  /** The refs git knows. */
  refs: string[]
  /** Every process asked for, started or not. */
  spawned: number
  isImmediate: boolean
}

let reading: { advance: (ms: number) => Promise<unknown> } | null = null

/** Stand for the engine beneath the plugin. */
function world($: Engine, on: On, over: Partial<World> = {}) {
  const state: World = {
    answers: {
      'task list': { stdout: TASKS, stderr: 'fetched from the remote\n' },
      'intent list': { stdout: INTENTS },
      'requirement list': { stdout: REQUIREMENTS },
      'document check': { stdout: [] },
    },
    runs: COPY,
    ran: [],
    copied: [],
    isPlaced: true,
    isUp: false,
    root: '/repo',
    top: '/repo',
    documentsAt: '/repo',
    tmpdir: '/tmp/x/',
    refs: ['origin/main', 'main'],
    branch: 'main',
    broken: {},
    spawned: 0,
    isImmediate: false,
    ...over,
  }
  mock.env(on, state.tmpdir === undefined ? {} : { TMPDIR: state.tmpdir })
  on('session.root', () => ({ value: state.root }))
  const clock = mock.clock(on, { now: 1_000_000 })
  reading = clock
  on('session.id', () => ({ value: 'sid' }))
  on('command.register', (_, e) => {
    state.isImmediate = e.immediate === true
    return { value: { command: 'asdlc' } }
  })
  on('ui.open', () => ({
    value: state.isPlaced
      ? { isPlaced: true as const }
      : { isPlaced: false as const, reason: 'no room' },
  }))
  on('ui.panes', () => ({
    value: state.isUp
      ? [{ id: 'asdlc', title: 't', isShown: true, isFocused: true, isPlaced: true }]
      : [],
  }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('turn.complete', (_, e) => ({ text: e.answer }) as never)
  on('ui.toast', () => ({ value: undefined }))
  on('ui.copy', (_, e) => {
    state.copied.push(e.text)
    return { value: { isCopied: true as const } }
  })
  on('process.run', (_, e) => {
    state.spawned += 1
    const [command, ...args] = e.argv
    const answered = (stdout: string, exitCode = 0, stderr = '') => ({
      value: {
        exitCode,
        stdout,
        stderr,
        isStdoutTruncated: false,
        isStderrTruncated: false,
      },
    })
    if (command === 'git') {
      if (args.includes('--abbrev-ref')) return answered(`${state.branch}\n`)
      return args.includes('--verify')
        ? answered('', state.refs.includes(args.at(-1) ?? '') ? 0 : 1)
        : answered(`${state.top}\n`)
    }
    const broken = state.broken[command ?? '']
    if (broken !== undefined) return answered('', 1, broken)
    if (command !== state.runs) throw new Error('could not start')
    const name = args.slice(0, 2).join(' ')
    state.ran.push(name)
    const folder = args[args.indexOf('--root') + 1]
    const isThere = !args.includes('--root') || folder === state.documentsAt
    const answer = isThere ? (state.answers[name] ?? {}) : {}
    const stdout =
      typeof answer.stdout === 'string'
        ? answer.stdout
        : JSON.stringify(answer.stdout ?? [])
    return answered(stdout, answer.exitCode, answer.stderr)
  })
  return Object.assign(state, { clock })
}

const run = ($: Engine, args = '') =>
  $.command.run({
    command: 'asdlc',
    args,
    origin: { kind: 'composer' },
    presentation: { isFullscreen: true, columns: 160 },
  } as Parameters<Engine['command']['run']>[0])

/** `/asdlc` answers before its read ends, so wait for the read too. */
async function show($: Engine, args = '') {
  const answer = await run($, args)
  await reading?.advance(1)
  return answer
}

const texts = async (ui: { findAll: (q: { type: string }) => Promise<{ text: string; props: Record<string, unknown> }[]> }) => [
  ...(await ui.findAll({ type: 'Text' })).map(one => one.text),
  ...(await ui.findAll({ type: 'Button' })).map(one => String(one.props.label)),
]

const has = (all: string[], part: string) => all.some(one => one.includes(part))

test('both widths draw every column, on every surface', async ($, on) => {
  const state = world($, on)
  await show($)
  for (const surface of SURFACES) {
    for (const columns of [60, 130]) {
      const ui = await $.ui.mount({ ...pane(columns), surface })
      await ui.press({ key: 'refresh' })
      const all = await texts(ui)
      for (const part of [
        'IN REVIEW 1',
        'READY 1',
        'NEEDS DOC 2',
        'CLAIMED 1',
        'DONE',
        '+ 1 waiting',
        '2 built intents',
        'needs you: 1 to review, 1 to start. 2 intents without tasks (open document PRs not seen).',
        '1 done task',
        'claims-status: 1 of 5 tasks done',
      ]) {
        expect(has(all, part), `${part} on ${surface} at ${columns}`).toBe(true)
      }
      await ui.unmount()
    }
  }
  expect(state.ran.filter(one => one === 'task list').length).toBeGreaterThan(0)
})

test('only commands that read are run, task list first', async ($, on) => {
  const state = world($, on)
  await show($, 'claims-status')
  expect(state.ran).toEqual([
    '-h',
    'task list',
    'intent list',
    'requirement list',
    'document check',
  ])
})

test('a card opens, copies its next step and goes back', async ($, on) => {
  const state = world($, on)
  await show($, 'claim-states')
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  expect(has(await texts(ui), 'requirement claim-states.R1')).toBe(true)
  await ui.press({ key: 'copy' })
  expect(state.copied).toEqual(['/asdlc:generating-a-plan claim-states'])
  expect(has(await texts(ui), 'Copied: ')).toBe(true)

  await ui.press({ key: 'back' })
  await ui.press({ key: 'task:claims-status/03-letters' })
  expect((await ui.find({ type: 'Link' }))?.props.href).toBe(PR)
  await ui.press({ key: 'back' })
  expect(has(await texts(ui), 'IN REVIEW 1')).toBe(true)
  await ui.unmount()
})

test('the intents view and unfolding', async ($, on) => {
  world($, on)
  await show($)
  const ui = await $.ui.mount({ ...pane(80), surface: 'desktop' })
  await ui.press({ key: 'refresh' })
  await ui.press({ key: 'unfold' })
  expect(await ui.find({ key: 'intent:older-work' })).toBeDefined()
  await ui.press({ key: 'toggle' })
  const all = await texts(ui)
  expect(has(all, '[#-------] 1/5')).toBe(true)
  expect(has(all, 'child of claims-status')).toBe(true)
  expect(has(all, '+ 1 more built')).toBe(true)
  await ui.unmount()
})

describe('states', () => {
  test('asdlc not found names what was tried', async ($, on) => {
    world($, on, { runs: '/nowhere' })
    expect((await show($, 'claims-status')).text).toBeUndefined()
    const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
    const all = await texts(ui)
    expect(has(all, 'No asdlc command ran.')).toBe(true)
    for (const command of [COPY, 'asdlc']) {
      expect(has(all, `${command}: `), command).toBe(true)
    }
    await ui.unmount()
  })

  test('a part that fails keeps its old data', async ($, on) => {
    const state = world($, on)
    await show($)
    const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
    await ui.press({ key: 'refresh' })
    state.answers['task list'] = { exitCode: 1, stdout: '', stderr: 'Error: boom' }
    await ui.press({ key: 'refresh' })
    const all = await texts(ui)
    expect(has(all, '! task list failed: Error: boom. Showing data from')).toBe(true)
    expect(has(all, 'IN REVIEW 1')).toBe(true)
    await ui.unmount()
  })

  test('no repository says so', async ($, on) => {
    const state = world($, on)
    state.answers['task list'] = { exitCode: 4, stdout: '', stderr: 'Error: no main' }
    await show($, 'claims-status')
    const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
    expect(has(await texts(ui), 'No repository or no main here.')).toBe(true)
    await ui.unmount()
  })

  test('a pane that is not placed says why, and reads nothing', async ($, on) => {
    const state = world($, on, { isPlaced: false })
    expect((await show($)).text).toBe('asdlc progress could not be shown: no room')
    expect(state.ran).toEqual([])
  })

  test('an unknown slug is said', async ($, on) => {
    world($, on)
    await show($, 'nope')
    const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
    await ui.press({ key: 'refresh' })
    expect(has(await texts(ui), 'No intent "nope" in this checkout.')).toBe(true)
    await ui.unmount()
  })
})

test('a slug given while a read is under way still opens its card', async ($, on) => {
  world($, on)
  await show($)
  expect((await show($, 'claim-states')).text).toBeUndefined()
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  expect(has(await texts(ui), 'requirement claim-states.R1')).toBe(true)
  await ui.unmount()
})

/** Open the pane, read it, and give every word drawn. */
async function drawn($: Engine, columns = 130) {
  await show($)
  const ui = await $.ui.mount({ ...pane(columns), surface: 'terminal' })
  await ui.press({ key: 'refresh' })
  const all = await texts(ui)
  return { ui, all }
}

const FAILED = { exitCode: 1, stdout: '', stderr: 'Error: boom' }

describe('what was not read', () => {
  test('a task list never read is unknown, not zero', async ($, on) => {
    const state = world($, on)
    state.answers['task list'] = FAILED
    const { ui, all } = await drawn($)
    for (const part of ['READY ?', 'CLAIMED ?', 'IN REVIEW ?', 'needs you: unknown']) {
      expect(has(all, part), part).toBe(true)
    }
    expect(has(all, 'tasks not on origin/main')).toBe(false)
    await ui.press({ key: 'toggle' })
    expect(has(await texts(ui), '?')).toBe(true)
    await ui.unmount()
  })

  test('an intent list never read is unknown, not zero', async ($, on) => {
    const state = world($, on)
    state.answers['intent list'] = FAILED
    const { ui, all } = await drawn($)
    expect(has(all, 'NEEDS DOC ?')).toBe(true)
    expect(has(all, 'Intents without tasks: unknown')).toBe(true)
    await ui.unmount()
  })

  test('without GitHub no PR and no review count is claimed', async ($, on) => {
    const state = world($, on)
    const rows = TASKS.filter(one => one.state !== 'in review')
    state.answers['task list'] = {
      stdout: rows,
      stderr: 'gh listed no pull requests, so no task reads as in review\n',
    }
    const { ui, all } = await drawn($)
    expect(has(all, 'PR unknown')).toBe(true)
    expect(has(all, 'review count unknown')).toBe(true)
    await ui.press({ key: 'task:claims-status/04-audit' })
    expect(has(await texts(ui), 'PR        unknown')).toBe(true)
    await ui.unmount()
  })

  test('what qualified the task rows stays with them', async ($, on) => {
    const state = world($, on)
    const warning = 'Warning: could not fetch from the remote, so this is as of the last fetch'
    state.answers['task list'] = {
      stdout: TASKS,
      stderr: `${warning}\ngh listed no pull requests, so no task reads as in review\n`,
    }
    const { ui } = await drawn($, 60)
    state.answers['task list'] = FAILED
    await ui.press({ key: 'refresh' })
    const all = await texts(ui)
    expect(has(all, `! ${warning}`)).toBe(true)
    expect(has(all, '! GitHub not read')).toBe(true)
    await ui.unmount()
  })
})

test('banners wrap, so a finding can be read whole', async ($, on) => {
  const state = world($, on)
  const message = 'a long message that would not fit on one line of a narrow pane'
  state.answers['document check'] = {
    exitCode: 1,
    stdout: [{ path: 'intent/a/spec.md', rule: 'r', message }],
  }
  const { ui } = await drawn($, 60)
  const line = (await ui.findAll({ type: 'Text' })).find(one =>
    one.text.includes(message),
  )
  expect(line?.props.wrap).toBe('wrap')
  await ui.unmount()
})

test('at 100 columns a task card keeps its number', async ($, on) => {
  const state = world($, on)
  state.answers['task list'] = {
    stdout: [{ ...TASKS[0], id: 'measuring-asdlc/08-first-suite' }],
  }
  const { ui, all } = await drawn($, 100)
  expect(has(all, 'measuring-asdlc/08')).toBe(true)
  expect(has(all, '~')).toBe(false)
  await ui.unmount()
})

test('an intent card lists its tasks and says to build them', async ($, on) => {
  world($, on)
  await show($, 'claims-status')
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  const all = await texts(ui)
  expect(has(all, 'build the open tasks')).toBe(true)
  expect(has(all, 'done      05-seed')).toBe(false)
  expect(has(all, '+ 1 done')).toBe(true)
  expect(has(all, '+ 1 built')).toBe(true)
  await ui.press({ key: 'unfold' })
  const open = await texts(ui)
  expect(has(open, 'done      05-seed')).toBe(true)
  expect(has(open, 'requirement claims-status.R1')).toBe(true)
  await ui.unmount()
})

test('a checkout behind origin/main asks for no tasks it can see', async ($, on) => {
  const state = world($, on)
  state.answers['intent list'] = {
    stdout: INTENTS.map(one =>
      one.slug === 'claims-status' ? { ...one, stage: 'plan' } : one,
    ),
  }
  const { ui, all } = await drawn($)
  expect(has(all, '2 intents without tasks')).toBe(true)
  expect(await ui.find({ key: 'intent:claims-status' })).toBeUndefined()
  await ui.unmount()
})

describe('where the session is', () => {
  test('nothing found is not an empty project', async ($, on) => {
    world($, on, { documentsAt: '/elsewhere' })
    const { ui, all } = await drawn($)
    expect(has(all, 'No asdlc documents found in /repo.')).toBe(true)
    expect(has(all, 'top of a repository that has a main branch')).toBe(true)
    expect(has(all, 'Nothing needs you')).toBe(false)
    await ui.unmount()
  })

  test('below the top of a repository the top is read', async ($, on) => {
    world($, on, { root: '/repo/src' })
    const { ui, all } = await drawn($)
    expect(has(all, 'IN REVIEW 1')).toBe(true)
    await ui.unmount()
  })

  test('with no TMPDIR the copy is looked for under /tmp', async ($, on) => {
    const state = world($, on, {
      tmpdir: undefined,
      runs: '/tmp/asdlc-sid/bin/asdlc',
    })
    await show($, 'claim-states')
    expect(state.ran).toContain('task list')
  })
})

test('the timer reads only while the pane is up', async ($, on) => {
  const state = world($, on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await state.clock.advance(60_000)
  expect(state.ran).toEqual([])
  state.isUp = true
  await state.clock.advance(60_000)
  expect(state.ran).toContain('task list')
})

test('the command registers to run while a turn does', async ($, on) => {
  const state = world($, on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  expect(state.isImmediate).toBe(true)
})

test('a turn end reads by the last try, and never for a subagent', async ($, on) => {
  // No asdlc anywhere, so no read ever succeeds.
  const state = world($, on, { isUp: true, runs: '/nowhere' })
  const end = async (agentId?: string) => {
    await $.turn.complete({
      answer: '',
      ...(agentId ? { agentId } : {}),
    } as Parameters<Engine['turn']['complete']>[0])
    await state.clock.advance(1)
  }
  await end('sub')
  expect(state.spawned).toBe(0)
  await end()
  const once = state.spawned
  expect(once).toBeGreaterThan(0)
  await end()
  expect(state.spawned).toBe(once)
  await state.clock.advance(21_000)
  await end()
  expect(state.spawned).toBe(once * 2)
})

test('tasks added on main take an intent out of built', async ($, on) => {
  const state = world($, on)
  state.answers['intent list'] = {
    stdout: INTENTS.map(one =>
      one.slug === 'claims-status' ? { ...one, stage: 'built' } : one,
    ),
  }
  const { ui, all } = await drawn($)
  expect(has(all, '2 built intents')).toBe(true)
  await ui.unmount()
})

test('an intent done on main stays listed behind it', async ($, on) => {
  const state = world($, on)
  state.answers['task list'] = { stdout: [TASKS[4]] }
  state.answers['intent list'] = {
    stdout: INTENTS.map(one =>
      one.slug === 'claims-status' ? { ...one, stage: 'plan' } : one,
    ),
  }
  const { ui, all } = await drawn($)
  expect(has(all, 'claims-status: every task on origin/main is done')).toBe(true)
  await ui.unmount()
})

describe('where tasks are read', () => {
  test('local main is named', async ($, on) => {
    world($, on, { refs: ['main'] })
    const { ui, all } = await drawn($)
    expect(has(all, 'Tasks: local main.')).toBe(true)
    await ui.unmount()
  })

  test('with no main the task states are warned of', async ($, on) => {
    world($, on, { refs: [] })
    const { ui, all } = await drawn($)
    expect(has(all, 'Tasks: working files.')).toBe(true)
    expect(has(all, '! No main branch')).toBe(true)
    await ui.unmount()
  })
})

test('at 100 columns a long slug is said once, broken at hyphens', async ($, on) => {
  const state = world($, on)
  state.answers['intent list'] = {
    stdout: [{ ...INTENTS[0], slug: 'remote-session-task-start' }],
  }
  const { ui, all } = await drawn($, 100)
  expect(all).toContain('remote-session-')
  expect(all).toContain('task-start')
  expect(has(all, 'remote-session-task-start')).toBe(false)
  expect(has(all, 'about claim-states')).toBe(false)
  await ui.unmount()
})

test('the next command is named above the lists', async ($, on) => {
  world($, on)
  await show($, 'claim-states')
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  await ui.press({ key: 'refresh' })
  const button = await ui.find({ key: 'copy' })
  expect(button?.props.label).toBe('copy /asdlc:generating-a-plan claim-states')
  expect(has(await texts(ui), 'next      write the plan')).toBe(true)
  await ui.unmount()
})

test('`/asdlc <slug>` answers before the read does', async ($, on) => {
  const state = world($, on)
  expect(await run($, 'claim-states')).toEqual({})
  expect(state.ran).not.toContain('document check')
  await state.clock.advance(1)
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  expect(has(await texts(ui), 'requirement claim-states.R1')).toBe(true)
  await ui.unmount()
})

test('a command that fails says why', async ($, on) => {
  world($, on, {
    runs: '/nowhere',
    broken: { [COPY]: 'Traceback\nError: no python 3.15\n' },
  })
  await show($)
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  expect(has(await texts(ui), `${COPY}: Error: no python 3.15`)).toBe(true)
  await ui.unmount()
})

test(
  'a configured command that is passed over is said',
  { options: { command: '/opt/asdlc' } },
  async ($, on) => {
    world($, on, { broken: { '/opt/asdlc': 'Error: broken' } })
    const { ui, all } = await drawn($)
    expect(
      has(all, '! The configured command /opt/asdlc did not run (Error: broken)'),
    ).toBe(true)
    expect(has(all, 'IN REVIEW 1')).toBe(true)
    await ui.unmount()
  },
)

test('banners scroll with the work, so they cannot crowd it out', async ($, on) => {
  const state = world($, on)
  state.answers['document check'] = {
    exitCode: 1,
    stdout: [{ path: 'intent/a/spec.md', rule: 'r', message: 'broken' }],
  }
  const { ui } = await drawn($, 60)
  const boxes = await ui.findAll({ type: 'Box' })
  const scrolled = boxes.find(one => one.props.overflowY === 'scroll')
  expect(scrolled?.text).toContain('1 document finding')
  await ui.unmount()
})

test('the header gives the time of the oldest rows shown', async ($, on) => {
  const state = world($, on)
  await show($)
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  await ui.press({ key: 'refresh' })
  const stamp = async () => (await texts(ui)).find(one => one.startsWith('as of '))
  const before = await stamp()
  await state.clock.advance(3_600_000)
  state.answers['task list'] = FAILED
  await ui.press({ key: 'refresh' })
  expect(before).toBeDefined()
  expect(await stamp()).toBe(before)
  await ui.unmount()
})

test('a checkout off main is flagged', async ($, on) => {
  world($, on, { branch: 'spec/claim-states' })
  const { ui, all } = await drawn($)
  expect(has(all, '! Not on main: spec/claim-states')).toBe(true)
  const line = (await ui.findAll({ type: 'Text' })).find(one =>
    one.text.startsWith('! Not on main'),
  )
  expect(line?.props.wrap).toBe('truncate-end')
  expect(all).toContain('Tasks: origin/main.')
  expect(has(all, 'Checkout may be unmerged')).toBe(false)
  await ui.unmount()
})

test('the intents view shows titles where there is room', async ($, on) => {
  world($, on)
  await show($)
  for (const [columns, isShown] of [[60, false], [130, true]] as const) {
    const ui = await $.ui.mount({ ...pane(columns), surface: 'terminal' })
    await ui.press({ key: 'toggle' })
    expect(has(await texts(ui), 'about claim-states'), `${columns}`).toBe(isShown)
    await ui.press({ key: 'toggle' })
    await ui.unmount()
  }
})

test('a closed intent and its tasks are drawn as closed', async ($, on) => {
  const state = world($, on)
  state.answers['intent list'] = {
    stdout: [{ ...INTENTS[1], stage: 'closed' }],
  }
  state.answers['task list'] = {
    stdout: [TASKS[4], { ...TASKS[0], state: 'closed' }],
  }
  state.answers['requirement list'] = { stdout: [] }
  await show($, 'claims-status')
  const ui = await $.ui.mount({ ...pane(60), surface: 'terminal' })
  const card = await texts(ui)
  expect(has(card, 'nothing, it is closed')).toBe(true)
  expect(has(card, '+ 1 done, 1 closed')).toBe(true)
  await ui.press({ key: 'unfold' })
  expect(has(await texts(ui), 'closed    01-status-endpoint')).toBe(true)
  await ui.press({ key: 'back' })
  const board = await texts(ui)
  expect(has(board, '1 closed intent')).toBe(true)
  expect(has(board, '1 closed task')).toBe(true)
  await ui.unmount()
})
