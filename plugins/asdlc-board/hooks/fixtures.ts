/** What asdlc prints with `--json`, after the shapes of `examples/claims`. */
const task = (id: string, state: string, more: object = {}) => ({
  id,
  title: `the ${id.split('/')[1]}`,
  state,
  step: '1',
  size: '3',
  branch: `task/${id}`,
  pull_request: null,
  own_plan: false,
  delivers: ['R1'],
  depends: [],
  ...more,
})

export const PR = 'https://github.com/o/r/pull/12'

export const TASKS = [
  task('claims-status/01-status-endpoint', 'ready'),
  task('claims-status/02-status-panel', 'waiting', {
    own_plan: true,
    depends: ['claims-status/01-status-endpoint'],
  }),
  task('claims-status/03-letters', 'in review', { pull_request: PR }),
  task('claims-status/04-audit', 'claimed'),
  task('claims-status/05-seed', 'done'),
]

const intent = (slug: string, stage: string, parent: string | null = null) => ({
  slug,
  title: `about ${slug}`,
  author: 'J. Ortiz',
  parent,
  stage,
  tasks: [],
})

export const INTENTS = [
  intent('claim-states', 'spec'),
  intent('claims-status', 'tasks'),
  intent('loss-adjuster-access', 'intent', 'claims-status'),
  intent('old-work', 'built'),
  intent('older-work', 'built'),
]

const requirement = (id: string, progress: string, standing = 'in force') => ({
  id,
  title: `requirement ${id}`,
  state: progress,
  standing,
  progress,
  replaces: null,
  replaced_by: null,
  retired_by: null,
  steps: [],
  tasks: [],
})

export const REQUIREMENTS = [
  requirement('claim-states.R1', 'approved'),
  requirement('claims-status.R1', 'built'),
  requirement('claims-status.R2', 'in tasks', 'replaced'),
  requirement('claims-status.R3', 'in tasks'),
]
