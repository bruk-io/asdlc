/** Drawing only: every word and order here comes from `model.ts`. */
import type { Elements, RenderSurface } from 'claude-code'

import type { ProgressData, TaskSource, View } from '../types'
import {
  WIDE_COLUMNS,
  banners,
  clock,
  copyFor,
  detail,
  fit,
  hasFolded,
  intentRows,
  intentsOf,
  isNothingFound,
  isOver,
  isSettled,
  layout,
  offMain,
  prNumber,
  summary,
  wrapName,
} from './model'
import type { Card, Column, Delivered, Detail } from './model'

export type Kit = Pick<Elements[RenderSurface], 'Box' | 'Text' | 'Button' | 'Link'>

export type Actions = {
  refresh: () => Promise<void>
  toggle: () => Promise<void>
  back: () => Promise<void>
  unfold: () => Promise<void>
  open: (card: string) => Promise<void>
  copy: (text: string, surface: RenderSurface) => Promise<void>
}

export type Screen = {
  data: ProgressData
  view: View
  /** Cells across the pane's body. */
  columns: number
}

/** Cells for an empty column: enough for `IN REVIEW 0`. */
const EMPTY_WIDTH = 12

function header({ Box, Text, Button }: Kit, screen: Screen, actions: Actions) {
  const { data, view } = screen
  // The oldest read on show: a part that failed keeps its earlier rows.
  const held = [data.tasks, data.intents, data.requirements, data.findings]
    .map(slot => slot.at)
    .filter(at => at !== null)
  const stamp = data.isLoading
    ? 'refreshing...'
    : held.length === 0
      ? ''
      : `as of ${clock(Math.min(...held))}`
  return (
    <Box flexDirection="row" gap={2} flexWrap="wrap">
      <Text bold>asdlc</Text>
      {view.screen === 'card' ? (
        <Button key="back" plain hotkey="b" label="back" onPress={actions.back} />
      ) : (
        <Button
          key="toggle"
          plain
          hotkey="v"
          label={view.screen === 'work' ? 'intents' : 'tasks'}
          onPress={actions.toggle}
        />
      )}
      <Button key="refresh" plain hotkey="r" label="refresh" onPress={actions.refresh} />
      <Text dimColor>{stamp}</Text>
    </Box>
  )
}

function card(
  { Box, Text, Button }: Kit,
  one: Card,
  width: number,
  isWide: boolean,
  actions: Actions,
) {
  // The hotkey's `1: ` takes three cells of the line.
  const room = Math.max(8, width - 3)
  const joined = one.note ? `${one.name}  ${one.note}` : one.name
  const isNoteBelow = isWide || joined.length > room
  // A name is never cut: it goes over as many lines as it takes, said once.
  const [first = '', ...rest] = wrapName(one.name, room)
  return (
    <Box key={`row:${one.key}`} flexDirection="column">
      <Button
        key={one.key}
        plain
        {...(one.hotkey ? { hotkey: one.hotkey } : {})}
        label={isNoteBelow ? first : joined}
        onPress={() => actions.open(one.key)}
      />
      <Box flexDirection="column" paddingLeft={3}>
        {isNoteBelow && rest.map(line => <Text>{line}</Text>)}
        {isNoteBelow &&
          one.note
            .split('  ')
            .filter(Boolean)
            .map(part => <Text wrap="wrap">{part}</Text>)}
        {one.title !== '' && (
          <Text dimColor wrap={isWide ? 'wrap' : 'truncate-end'}>
            {one.title}
          </Text>
        )}
      </Box>
    </Box>
  )
}

function column(
  kit: Kit,
  one: Column,
  width: number,
  isWide: boolean,
  screen: Screen,
  actions: Actions,
  hasUnfold: boolean,
) {
  const { Box, Text, Button } = kit
  const isDone = one.id === 'done'
  const folded = one.folded.map(line => (
    <Text dimColor wrap="wrap">
      {line}
    </Text>
  ))
  return (
    <Box
      key={one.id}
      flexDirection="column"
      {...(isWide ? { width } : {})}
    >
      <Text bold>
        {isDone ? one.heading : `${one.heading} ${one.count ?? '?'}`}
      </Text>
      {isWide && <Text dimColor>{'-'.repeat(width - 1)}</Text>}
      {one.unknown && <Text dimColor>{one.unknown}</Text>}
      {isDone && folded}
      {one.cards.map(each => card(kit, each, width, isWide, actions))}
      {!isDone && folded}
      {!one.unknown && !one.folded.length && one.cards.length === 0 && (
        <Text dimColor>-</Text>
      )}
      {hasUnfold && (
        <Button
          key="unfold"
          plain
          hotkey="d"
          label={screen.view.isUnfolded ? 'fold' : 'show'}
          onPress={actions.unfold}
        />
      )}
    </Box>
  )
}

function work(kit: Kit, screen: Screen, actions: Actions) {
  const { Box, Text } = kit
  const { data, view, columns } = screen
  const isWide = columns >= WIDE_COLUMNS
  const shown = layout(data, isWide, view.isUnfolded)
  // Side by side, a column with nothing in it gives its room to the others.
  const isBare = (one: Column) => !one.cards.length && !one.folded.length
  const bare = shown.filter(isBare).length
  const even = Math.floor((columns - 4) / 5)
  const full = Math.floor(
    (columns - 4 - bare * EMPTY_WIDTH) / Math.max(1, shown.length - bare),
  )
  const widthOf = (one: Column) =>
    !isWide ? columns : isBare(one) ? Math.min(EMPTY_WIDTH, even) : full
  // `d` sits under DONE, or under READY when only waiting tasks are folded.
  const hasOver = intentsOf(data).some(isOver)
  const unfoldIn = hasFolded(data) ? (hasOver ? 'done' : 'ready') : undefined
  return (
    <Box flexDirection={isWide ? 'row' : 'column'} gap={1} alignItems="flex-start">
      {data.intents.at !== null && data.intents.rows.length === 0 && (
        <Text dimColor>No intents in this checkout yet.</Text>
      )}
      {shown.map(one =>
        column(kit, one, widthOf(one), isWide, screen, actions, one.id === unfoldIn),
      )}
    </Box>
  )
}

function intents(kit: Kit, screen: Screen, actions: Actions) {
  const { Box, Text, Button } = kit
  const { data, view, columns } = screen
  const { rows, folded, foldedAs } = intentRows(data, view.isUnfolded)
  const isRoomy = columns >= 60
  // As wide as the longest slug where the other columns leave that much.
  const longest = Math.max(0, ...rows.map(row => row.slug.length))
  const slugWidth = Math.max(
    12,
    Math.min(longest, columns - (isRoomy ? 36 : 12)),
  )
  const titleWidth = columns - slugWidth - 38
  const hasTitle = titleWidth >= 20
  const none =
    data.intents.at === null
      ? 'The intent list was not read.'
      : 'No intents in this checkout yet.'
  const line = (
    slug: string,
    stage: string,
    tasks: string,
    reqs: string,
    title: string,
  ) => {
    const start = `${slug.padEnd(slugWidth)}  ${stage.padEnd(6)}`
    if (!isRoomy) return `${slug.padEnd(slugWidth)}  ${stage}`
    const counts = `${start}  ${tasks.padEnd(16)}  ${reqs}`
    return hasTitle
      ? `${start}  ${tasks.padEnd(16)}  ${reqs.padEnd(5)}  ${fit(title, titleWidth)}`
      : counts
  }
  return (
    <Box flexDirection="column">
      <Text dimColor>{`   ${line('intent', 'stage', 'tasks', 'reqs', 'title')}`}</Text>
      {rows.length === 0 && <Text dimColor>{none}</Text>}
      {rows.map(row => {
        const [first = '', ...rest] = wrapName(row.slug, slugWidth)
        return (
          <Box key={`row:${row.key}`} flexDirection="column">
            <Box flexDirection="row">
              {!row.hotkey && <Text>{'   '}</Text>}
              <Button
                key={row.key}
                plain
                {...(row.hotkey ? { hotkey: row.hotkey } : {})}
                label={line(first, row.stage, row.tasks, row.requirements, row.title)}
                onPress={() => actions.open(row.key)}
              />
            </Box>
            {rest.map(part => (
              <Text>{`   ${part}`}</Text>
            ))}
            {!isRoomy && (
              <Text dimColor>{`     tasks ${row.tasks}  reqs ${row.requirements}`}</Text>
            )}
            {row.parent && <Text dimColor>{`     child of ${row.parent}`}</Text>}
          </Box>
        )
      })}
      {folded > 0 && <Text dimColor>{`   + ${folded} more ${foldedAs}`}</Text>}
      {(folded > 0 || view.isUnfolded) && (
        <Button
          key="unfold"
          plain
          hotkey="d"
          label={view.isUnfolded ? 'fold' : 'show'}
          onPress={actions.unfold}
        />
      )}
    </Box>
  )
}

function requirementList(
  { Box, Text }: Kit,
  label: string,
  rows: Delivered[] | null,
  built = 0,
) {
  return (
    <Box flexDirection="column">
      <Text bold>{label}</Text>
      {rows === null && <Text dimColor> unknown, not read</Text>}
      {rows?.length === 0 && built === 0 && <Text dimColor> none</Text>}
      {rows?.map(row => (
        <Box key={`req:${row.id}`} flexDirection="column">
          <Text>{` ${row.id}  ${row.progress}`}</Text>
          <Box paddingLeft={3}>
            <Text dimColor wrap="wrap">
              {row.title}
            </Text>
          </Box>
        </Box>
      ))}
      {built > 0 && <Text dimColor>{` + ${built} built`}</Text>}
    </Box>
  )
}

function cardBody(
  kit: Kit,
  found: Detail,
  isGitHubUnread: boolean,
  isUnfolded: boolean,
  actions: Actions,
) {
  const { Box, Text, Button, Link } = kit
  const field = (name: string, value: string) => (
    <Text>{`${name.padEnd(9)} ${value}`}</Text>
  )
  const copy = copyFor(found)
  const button = copy && (
    <Button
      key="copy"
      plain
      hotkey="y"
      label={`copy ${found.kind === 'intent' ? copy.text : copy.label}`}
      onPress={press => actions.copy(copy.text, press.surface)}
    />
  )
  if (found.kind === 'intent') {
    const { intent, next, tasks, requirements } = found
    const open = tasks?.filter(one => !isSettled(one)) ?? []
    const settled = (tasks?.length ?? 0) - open.length
    const tally = (['done', 'closed'] as const)
      .map(state => ({ state, n: tasks?.filter(one => one.state === state).length }))
      .flatMap(({ state, n }) => (n ? [`${n} ${state}`] : []))
      .join(', ')
    const unbuilt = requirements?.filter(one => one.progress !== 'built') ?? []
    const built = (requirements?.length ?? 0) - unbuilt.length
    return (
      <Box flexDirection="column">
        <Text bold>{intent.slug}</Text>
        <Text wrap="wrap">{intent.title}</Text>
        {field('stage', intent.stage)}
        {field('next', next)}
        {button}
        {intent.parent && field('child of', intent.parent)}
        <Box flexDirection="column">
          <Text bold>tasks</Text>
          {tasks === null && <Text dimColor> unknown, not read</Text>}
          {tasks?.length === 0 && <Text dimColor> none</Text>}
          {(isUnfolded ? tasks : open)?.map(one => (
            <Text wrap="wrap">{` ${one.state.padEnd(9)} ${one.name}`}</Text>
          ))}
          {!isUnfolded && tally && <Text dimColor>{` + ${tally}`}</Text>}
        </Box>
        {requirementList(
          kit,
          'requirements',
          requirements && (isUnfolded ? requirements : unbuilt),
          isUnfolded ? 0 : built,
        )}
        {settled + built > 0 && (
          <Button
            key="unfold"
            plain
            hotkey="d"
            label={isUnfolded ? 'fold' : 'show'}
            onPress={actions.unfold}
          />
        )}
      </Box>
    )
  }
  const { task, after, delivers } = found
  return (
    <Box flexDirection="column">
      <Text bold>{task.id}</Text>
      <Text wrap="wrap">{task.title}</Text>
      {field('state', task.state)}
      {field('step', task.step)}
      {field('size', task.size)}
      {field('branch', task.branch)}
      {task.own_plan && field('plan', 'own plan')}
      {task.pull_request ? (
        <Box flexDirection="row">
          <Text>{'PR        '}</Text>
          <Link href={task.pull_request} label={prNumber(task.pull_request)} />
        </Box>
      ) : (
        field('PR', isGitHubUnread ? 'unknown' : 'none')
      )}
      {after.map((one, index) =>
        field(index === 0 ? 'after' : '', `${one.state.padEnd(8)} ${one.name}`),
      )}
      {requirementList(kit, 'delivers', delivers)}
      {button}
    </Box>
  )
}

/** Why the card asked for is not there, or not there yet. */
function missingCard(data: ProgressData, card: string | null): string {
  if (data.isLoading) return 'Loading from asdlc...'
  if (!card?.startsWith('intent:')) return 'That card is no longer listed.'
  return data.intents.at === null
    ? 'The intent list was not read.'
    : `No intent "${card.slice('intent:'.length)}" in this checkout.`
}

function body(kit: Kit, screen: Screen, actions: Actions) {
  const { Text } = kit
  const { data, view } = screen
  if (data.at === null) {
    return data.isLoading || banners(data).length === 0 ? (
      <Text dimColor>Loading from asdlc...</Text>
    ) : (
      <Text dimColor>Nothing read yet.</Text>
    )
  }
  if (isNothingFound(data)) {
    return (
      <Text wrap="wrap">
        Start the session at the top of a repository that has a main branch.
      </Text>
    )
  }
  if (view.screen === 'intents') return intents(kit, screen, actions)
  if (view.screen === 'card') {
    const found = view.card ? detail(data, view.card) : null
    return found ? (
      cardBody(kit, found, data.isGitHubUnread, view.isCardUnfolded, actions)
    ) : (
      <Text dimColor wrap="wrap">
        {missingCard(data, view.card)}
      </Text>
    )
  }
  return work(kit, screen, actions)
}

const SOURCES: Record<TaskSource | 'unchecked', string> = {
  'origin/main': 'Tasks: origin/main.',
  main: 'Tasks: local main.',
  files: 'Tasks: working files.',
  unchecked: 'Tasks: source not checked.',
}

export function pane(kit: Kit, screen: Screen, actions: Actions) {
  const { Box, Text } = kit
  const { data, view, columns } = screen
  if (data.fatal) {
    return (
      <Box flexDirection="column">
        {header(kit, screen, actions)}
        {data.fatal.map(line => (
          <Text wrap="wrap">{line}</Text>
        ))}
      </Box>
    )
  }
  const isWide = columns >= WIDE_COLUMNS
  const off = offMain(data)
  const tasksFrom = SOURCES[data.tasksFrom ?? 'unchecked']
  return (
    <Box flexDirection="column">
      {header(kit, screen, actions)}
      {data.at !== null && <Text wrap="wrap">{summary(data)}</Text>}
      {view.message && <Text wrap="wrap">{view.message}</Text>}
      {/* What stays put is kept short: the scroll Box gets the rows left over. */}
      <Box overflowY="scroll" flexDirection="column" marginTop={1}>
        {off && (
          <Text color="warning" wrap="truncate-end">
            {off}
          </Text>
        )}
        {banners(data).map(line => (
          <Text color="warning" wrap="wrap">
            {line}
          </Text>
        ))}
        {body(kit, screen, actions)}
      </Box>
      <Box marginTop={1}>
        <Text dimColor wrap="truncate-end">
          {/* Off main, the warning above has said it about the checkout. */}
          {off
            ? tasksFrom
            : isWide
              ? `Intents and requirements: this checkout, may be unmerged or behind main. ${tasksFrom}`
              : `Checkout may be unmerged or old. ${tasksFrom}`}
        </Text>
      </Box>
    </Box>
  )
}
