import { describe, expect, test } from 'claude-code/testing'

import type { ProgressData } from '../types'
import { INTENTS, PR, REQUIREMENTS, TASKS } from './fixtures'
import {
  EMPTY_DATA,
  banners,
  bar,
  candidates,
  copyFor,
  detail,
  intentRows,
  judge,
  layout,
  mergeSlot,
  offMain,
  parseArgs,
  parseIntents,
  parseRequirements,
  parseTasks,
  shortId,
  summary,
  warningsIn,
  wrapName,
} from './model'

const slot = <T>(rows: T[]) => ({ rows, at: 1, error: null })

const data = (): ProgressData => ({
  ...EMPTY_DATA,
  tasks: slot(parseTasks(JSON.stringify(TASKS))),
  intents: slot(parseIntents(JSON.stringify(INTENTS))),
  requirements: slot(parseRequirements(JSON.stringify(REQUIREMENTS))),
  at: 1,
})

const exit = (exitCode: number, stdout: string, stderr = '') => ({
  exitCode,
  stdout,
  stderr,
  isStdoutTruncated: false,
})

describe('reading', () => {
  test('a list with findings, at exit 1, is data', () => {
    expect(judge(exit(1, '[{"id":"a"}]'), stdout => [stdout])).toEqual({
      kind: 'rows',
      rows: ['[{"id":"a"}]'],
    })
  })

  test('exit 4 is no repository, other exits fail with the error line', () => {
    expect(judge(exit(4, '', 'Error: no main\n'), parseTasks)).toEqual({
      kind: 'no-repository',
      line: 'Error: no main',
    })
    expect(judge(exit(2, '', 'Usage: x\nError: bad'), parseTasks)).toEqual({
      kind: 'failed',
      line: 'Error: bad',
    })
  })

  test('bad JSON and unknown states fail without throwing', () => {
    expect(judge(exit(0, '[{'), parseTasks)).toEqual({
      kind: 'failed',
      line: 'did not print JSON',
    })
    const odd = JSON.stringify([{ ...TASKS[0], state: 'lost' }])
    expect(judge(exit(0, odd), parseTasks)).toEqual({
      kind: 'failed',
      line: 'printed an unknown state: lost',
    })
  })

  test('a failed read keeps what was read before', () => {
    expect(mergeSlot(slot([1]), { kind: 'failed', line: 'x' }, 9)).toEqual({
      rows: [1],
      at: 1,
      error: 'x',
    })
  })

  test('each warning is said once', () => {
    expect(warningsIn(['Warning: a\nread 3', 'Warning: a\n'])).toEqual(['Warning: a'])
  })
})

describe('layout', () => {
  test('wide keeps five columns, left to right', () => {
    expect(layout(data(), true, false).map(c => c.id)).toEqual([
      'needs',
      'ready',
      'claimed',
      'review',
      'done',
    ])
  })

  test('narrow orders by who has to act and numbers cards as drawn', () => {
    const columns = layout(data(), false, false)
    expect(columns.map(c => c.id)).toEqual([
      'review',
      'ready',
      'claimed',
      'needs',
      'done',
    ])
    expect(columns.flatMap(c => c.cards.map(card => card.hotkey))).toEqual([
      '1',
      '2',
      '3',
      '4',
      '5',
    ])
  })

  test('waiting tasks and built intents are folded until unfolded', () => {
    const folded = layout(data(), false, false)
    expect(folded.find(c => c.id === 'ready')?.folded).toEqual(['+ 1 waiting'])
    expect(folded.find(c => c.id === 'done')?.folded).toEqual([
      '1 done task',
      'claims-status: 1 of 5 tasks done',
      '2 built intents',
    ])
    const open = layout(data(), false, true)
    expect(open.find(c => c.id === 'ready')?.cards[1]?.note).toBe('waiting  after 01')
    expect(open.find(c => c.id === 'done')?.cards).toHaveLength(2)
  })

  test('a tenth card has no digit', () => {
    const many = data()
    many.tasks = slot(
      Array.from({ length: 10 }, (_, n) => ({
        ...many.tasks.rows[0]!,
        id: `claims-status/${n}-x`,
      })),
    )
    expect(layout(many, false, false)[0]?.cards.at(-1)?.hotkey).toBeNull()
  })

  test('an intent with tasks but no rows says they are not on main', () => {
    const none = { ...data(), tasks: slot([]) }
    const needs = layout(none, false, false).find(c => c.id === 'needs')
    expect(needs?.cards.find(c => c.name === 'claims-status')?.note).toBe(
      'tasks not on origin/main  reqs 1/2',
    )
  })

  test('the summary counts what needs the person', () => {
    expect(summary(data())).toBe(
      'needs you: 1 to review, 1 to start. 2 intents without tasks (open document PRs not seen).',
    )
    expect(summary({ ...data(), tasks: slot([]), intents: slot([]) })).toBe(
      'Nothing needs you. 0 claimed, 0 waiting.',
    )
    expect(summary(EMPTY_DATA)).toBe(
      'needs you: unknown, the task list was not read',
    )
  })
})

describe('other views', () => {
  test('intent rows run from nearest built, folding all built but one', () => {
    const { rows, folded } = intentRows(data(), false)
    expect(rows.map(row => row.slug)).toEqual([
      'claims-status',
      'claim-states',
      'loss-adjuster-access',
      'old-work',
    ])
    expect(folded).toBe(1)
    expect(rows[0]?.tasks).toBe('[#-------] 1/5')
    expect(rows[0]?.requirements).toBe('1/2')
  })

  test('a bar is full only when everything is done', () => {
    expect(bar(10, 11)).toBe('[#######-]')
    expect(bar(11, 11)).toBe('[########]')
  })

  test('y copies the next step for each kind of card', () => {
    const copied = (key: string) => copyFor(detail(data(), key)!)?.text
    expect(copied('task:claims-status/01-status-endpoint')).toBe(
      'asdlc task start claims-status/01-status-endpoint',
    )
    expect(copied('task:claims-status/03-letters')).toBe(PR)
    expect(copied('task:claims-status/04-audit')).toBe(
      'task/claims-status/04-audit',
    )
    expect(copied('intent:claim-states')).toBe(
      '/asdlc:generating-a-plan claim-states',
    )
    expect(copied('task:claims-status/05-seed')).toBeUndefined()
  })
})

describe('banners', () => {
  test('a failed part says how old its data is', () => {
    const failed = data()
    failed.tasks = { ...failed.tasks, error: 'timed out' }
    expect(banners(failed)[0]).toMatch(
      /^! task list failed: timed out\. Showing data from \d\d:\d\d\.$/,
    )
  })

  test('findings and GitHub are said', () => {
    const odd = data()
    odd.findings = slot([{ path: 'intent/a/spec.md', rule: 'r', message: 'm' }])
    odd.warnings = ['Warning: 1 finding(s) in the documents, so']
    odd.isGitHubUnread = true
    expect(banners(odd)).toEqual([
      '! 1 document finding',
      '  intent/a/spec.md  r: m',
      '! GitHub not read: no task shows as in review',
    ])
  })
})

describe('what the checkout lacks', () => {
  const lacking = (): ProgressData => {
    const all = data()
    all.intents = slot(all.intents.rows.filter(i => i.slug !== 'claims-status'))
    return all
  }

  test('an intent only the tasks name is listed, not warned of', () => {
    const row = intentRows(lacking(), false).rows[0]
    expect(row?.slug).toBe('claims-status')
    expect(row?.title).toBe('not in this checkout')
    expect(row?.tasks).toBe('[#-------] 1/5')
    expect(row?.requirements).toBe('?')
    expect(banners(lacking())).toEqual([])
    const found = detail(lacking(), 'intent:claims-status')
    expect(found?.kind === 'intent' && found.requirements).toBeNull()
  })

  test('none is made up while the intent list is unread', () => {
    const unread = { ...data(), intents: { rows: [], at: null, error: 'x' } }
    expect(intentRows(unread, false).rows).toEqual([])
  })

  test('off main is one line, the branch last', () => {
    expect(offMain({ ...data(), branch: 'spec/a' })).toBe('! Not on main: spec/a')
    expect(offMain({ ...data(), branch: 'HEAD' })).toBe('! Not on main: detached HEAD')
    expect(offMain({ ...data(), branch: 'main' })).toBeNull()
    expect(offMain(data())).toBeNull()
  })
})

describe('findings', () => {
  test('a warning about main outlives findings in the checkout', () => {
    const odd = data()
    odd.tasksFrom = 'origin/main'
    odd.findings = slot([{ path: 'p', rule: 'r', message: 'm' }])
    odd.taskWarnings = [
      'Warning: 2 finding(s) in the documents, so this may be wrong. Run: x',
    ]
    expect(banners(odd)).toContain(
      '! Warning: 2 finding(s) in the documents on origin/main, so the task states may be wrong',
    )
  })

  test('a dotted requirement is another intent\'s', () => {
    const odd = data()
    odd.tasks = slot([{ ...odd.tasks.rows[0]!, delivers: ['claim-states.R1'] }])
    const found = detail(odd, `task:${odd.tasks.rows[0]!.id}`)
    expect(found?.kind === 'task' && found.delivers[0]?.title).toBe(
      'requirement claim-states.R1',
    )
  })

  test('a slug breaks after hyphens', () => {
    expect(wrapName('remote-session-task-start', 16)).toEqual([
      'remote-session-',
      'task-start',
    ])
    expect(wrapName('abcdefghij', 4)).toEqual(['abcd', 'efgh', 'ij'])
  })
})

describe('the shell', () => {
  test('asdlc is looked for in order', () => {
    expect(candidates('', '/tmp/x/', 'sid')).toEqual([
      '/tmp/x/asdlc-sid/bin/asdlc',
      'asdlc',
    ])
    expect(candidates('/opt/asdlc', undefined, 'sid')).toEqual([
      '/opt/asdlc',
      '/tmp/asdlc-sid/bin/asdlc',
      'asdlc',
    ])
  })

  test('the command takes `full` and a slug', () => {
    expect(parseArgs(' full claims-status ')).toEqual({
      isFull: true,
      slug: 'claims-status',
    })
    expect(parseArgs('')).toEqual({ isFull: false, slug: null })
  })

  test('a task name wraps whole, with its number', () => {
    expect(wrapName('measuring-asdlc/08', 16)).toEqual(['measuring-', 'asdlc/08'])
  })

  test('a task id is shortened to its number', () => {
    expect(shortId('measuring-asdlc/08-first-suite')).toBe('measuring-asdlc/08')
  })
})

describe('a closed intent', () => {
  const withClosed = (stage: string, states: string[]): ProgressData => ({
    ...data(),
    intents: slot(
      parseIntents(JSON.stringify([{ ...INTENTS[1], slug: 'dropped', stage }])),
    ),
    tasks: slot(
      parseTasks(
        JSON.stringify(
          states.map((state, n) => ({ ...TASKS[0], id: `dropped/0${n}-x`, state })),
        ),
      ),
    ),
    requirements: slot([]),
  })
  const stage = (all: ProgressData) => intentRows(all, false).rows[0]?.stage

  test('is read, with its tasks, and asks for nothing', () => {
    const all = withClosed('closed', ['done', 'closed'])
    expect(stage(all)).toBe('closed')
    expect(layout(all, false, false).find(c => c.id === 'needs')).toBeUndefined()
    expect(layout(all, false, false).find(c => c.id === 'done')?.folded).toEqual([
      '1 done task',
      '1 closed task',
      '1 closed intent',
    ])
    const cards = layout(all, false, true).flatMap(c => c.cards)
    expect(cards.map(card => [card.name, card.note])).toEqual([['dropped', 'closed']])
    expect(summary(all)).toBe('Nothing needs you. 0 claimed, 0 waiting.')
    const found = detail(all, 'intent:dropped')!
    expect(found.kind === 'intent' && found.next).toBe('nothing, it is closed')
    expect(copyFor(found)).toBeNull()
  })

  test('with no tasks stays closed', () => {
    expect(stage(withClosed('closed', []))).toBe('closed')
  })

  test('on main is closed in a checkout that is behind', () => {
    expect(stage(withClosed('tasks', ['closed']))).toBe('closed')
  })

  test('not yet on main still shows its open tasks', () => {
    expect(stage(withClosed('closed', ['ready']))).toBe('tasks')
  })

  test('that only the tasks name is closed too', () => {
    const all = { ...withClosed('closed', ['closed']), intents: slot([]) }
    expect(stage(all)).toBe('closed')
  })

  test('is folded after one built intent', () => {
    const all = data()
    all.intents = slot(
      all.intents.rows.map(one =>
        one.slug === 'older-work' ? { ...one, stage: 'closed' as const } : one,
      ),
    )
    const { rows, folded, foldedAs } = intentRows(all, false)
    expect(rows.at(-1)?.slug).toBe('old-work')
    expect([folded, foldedAs]).toEqual([1, 'closed'])
  })
})
