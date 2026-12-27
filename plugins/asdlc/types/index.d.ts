export type Stage = 'intent' | 'spec' | 'plan' | 'tasks' | 'built' | 'closed'
export type TaskState = 'waiting' | 'ready' | 'claimed' | 'in review' | 'done' | 'closed'

export type Intent = {
  slug: string
  title: string
  parent: string | null
  stage: Stage
  /** Named by task rows on main, with no documents in this checkout. */
  isElsewhere?: boolean
}

export type Task = {
  id: string
  title: string
  state: TaskState
  step: string
  size: string
  branch: string
  pull_request: string | null
  own_plan: boolean
  delivers: string[]
  depends: string[]
}

export type Requirement = {
  id: string
  title: string
  standing: string
  progress: string
}

export type Finding = { path: string; rule: string; message: string }

export type Part = 'tasks' | 'intents' | 'requirements' | 'findings'

/** One part of what is shown: what was last read, when, and why the last read failed. */
export type Slot<T> = {
  rows: T[]
  at: number | null
  error: string | null
}

/** Where `task list` read the documents: main, or the files with no main. */
export type TaskSource = 'origin/main' | 'main' | 'files'

export type ProgressData = {
  tasks: Slot<Task>
  intents: Slot<Intent>
  requirements: Slot<Requirement>
  findings: Slot<Finding>
  /** Warnings of the reads other than `task list`, from the last run. */
  warnings: string[]
  /** Warnings that came with the task rows held, kept and replaced with them. */
  taskWarnings: string[]
  /** Whether the task rows held were read without GitHub. */
  isGitHubUnread: boolean
  /** Where the task rows held were read; null when git was not asked. */
  tasksFrom: TaskSource | null
  /** When the last read started, whether or not it worked. */
  triedAt: number | null
  /** The folder the held rows were asked about. */
  folder: string | null
  /** That folder's branch, `HEAD` when detached; null when git did not say. */
  branch: string | null
  /** The configured command that did not run, and why; null otherwise. */
  skipped: { command: string; line: string } | null
  /** Why nothing can be read at all, as the lines to show; null otherwise. */
  fatal: string[] | null
  at: number | null
  isLoading: boolean
}

export type View = {
  screen: 'work' | 'intents' | 'card'
  /** The open card's key (`task:<id>` or `intent:<slug>`). */
  card: string | null
  /** The screen `back` returns to. */
  from: 'work' | 'intents'
  isUnfolded: boolean
  /** Whether the open intent card shows its done tasks and built requirements. */
  isCardUnfolded: boolean
  message: string | null
}

declare module 'claude-code' {
  interface PluginState {
    asdlc: { data: Shaped<ProgressData>; view: Shaped<View> }
  }
}
