"""What is wrong between documents, and the library that holds them all."""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from asdlc.domain.documents import (
    CONSTRAINTS,
    CONSTRAINTS_MET,
    Document,
    Finding,
    Kind,
    Mark,
    constraint_items,
    filled,
    intent_of,
    label,
    listed,
    of_kind,
    parse,
    place,
    qualify,
    step_delivers,
    table_rows,
)
from asdlc.domain.policies import PATH as POLICY_LIST
from asdlc.domain.policies import Policy, policies
from asdlc.domain.requirements import Requirement, Standing, requirements

_ANSWERS = ("answered", "carried")
_WHY = "Why"

# Why a reader could not read an entry, as it is handed to `lint`, and how to say it.
_DANGLING = "dangling-symlink"
_UNREAD = frozendict(
    {
        _DANGLING: "it is a symlink to a file that is not there",
        "directory": "it is a directory",
        "not-utf-8": "it is not UTF-8 text",
        "permission": "you do not have permission to open it",
    }
)
# The start of the name of the lock file Emacs leaves while a file is being edited.
_LOCK = ".#"


def _plain(text: str) -> str:
    """Give a constraint as it is compared: spacing, case and a final stop aside."""
    return " ".join(text.split()).rstrip(".").casefold()


def _replacement_cycles(
    replaces: Mapping[str, str | None],
) -> tuple[tuple[str, ...], ...]:
    """Find the requirements that replace each other, or themselves.

    Follow what each id replaces until the chain ends, leaves `replaces` or meets
    an id already walked. Start each cycle at its first id, and sort the cycles.
    """
    walked: set[str] = set()
    cycles: list[tuple[str, ...]] = []
    for start in replaces:
        path: dict[str, int] = {}
        id: str | None = start
        while id is not None and id in replaces and id not in walked:
            walked.add(id)
            path[id] = len(path)
            id = replaces[id]
        if id is not None and id in path:
            cycle = list(path)[path[id] :]
            first = cycle.index(min(cycle))
            cycles.append(tuple(cycle[first:] + cycle[:first]))
    return tuple(sorted(cycles))


def _cycles(depends: Mapping[str, Sequence[str]]) -> tuple[tuple[str, ...], ...]:
    """Group the tasks of one intent that wait on each other.

    Follow only the names that are other tasks of `depends`. Two tasks are in one
    group when each reaches the other, so cycles that share a task are one group.
    Sort the names in a group, and the groups by their first name.
    """
    reaches: dict[str, set[str]] = {}
    for start in depends:
        seen: set[str] = set()
        stack = [start]
        while stack:
            task = stack.pop()
            for other in depends[task]:
                if other in depends and other != task and other not in seen:
                    seen.add(other)
                    stack.append(other)
        reaches[start] = seen
    groups = {
        tuple(sorted({task, *(o for o in seen if task in reaches[o])}))
        for task, seen in reaches.items()
    }
    return tuple(sorted(group for group in groups if len(group) > 1))


def _policy_findings(
    documents: Sequence[Document],
    declared: Sequence[Policy],
    skills: Collection[str] | None,
) -> tuple[Finding, ...]:
    """Find a name no list declares, and a repository's policy with no skill.

    A retired policy stays declared, and is not asked for its skill. A plugin's
    skill, which has a ':' in its name, is checked against the list only.
    """
    names = {policy.name for policy in declared}
    findings = [
        Finding(
            spec.path,
            "policy",
            f"'{name}' is in this spec's policies and {POLICY_LIST} does not "
            "declare it",
        )
        for spec in of_kind(documents, Kind.SPEC)
        for name in filled(listed(spec, "policies"))
        if name not in names
    ]
    if skills is not None:
        findings += [
            Finding(
                POLICY_LIST,
                "policy-skill",
                f"'{policy.name}' is a policy in use with no "
                f".claude/skills/{policy.name}/SKILL.md",
            )
            for policy in declared
            if not policy.retired
            and ":" not in policy.name
            and policy.name not in skills
        ]
    return tuple(findings)


@dataclass(frozen=True)
class _Index:
    """The documents as the rules look them up.

    `places` is where each unread document would be, and `concerns` gathers, for
    each unread path, the intents a finding was left out for because of it.
    """

    intents: Mapping[str, Document]
    specs: Mapping[str, Document]
    plans: Mapping[str, Document]  # each intent's own plan
    task_plans: Sequence[Document]
    tasks: Sequence[Document]
    closed: Sequence[Document]
    known: Mapping[str, Requirement]
    places: Mapping[tuple[Kind, str, str | None], str]
    concerns: Mapping[str, set[str]] = field(default_factory=dict)

    def hidden(
        self, about: str, kind: Kind, slug: str, task: str | None = None
    ) -> bool:
        """Say whether a document is there unread, so intent `about` is not told."""
        path = self.places.get((kind, slug, task))
        if path is None:
            return False
        self.concerns[path].add(about)
        return True

    def unknown(self, about: str, id: str) -> bool:
        """Say whether no spec has `id`, and no unread spec could have it."""
        return id not in self.known and not self.hidden(about, Kind.SPEC, intent_of(id))


def _index(documents: Sequence[Document], unread: Collection[str]) -> _Index:
    """Build the index of the documents, with the paths that could not be read."""
    return _Index(
        intents={d.slug: d for d in of_kind(documents, Kind.INTENT)},
        specs={d.slug: d for d in of_kind(documents, Kind.SPEC)},
        plans={d.slug: d for d in of_kind(documents, Kind.PLAN)},
        task_plans=of_kind(documents, Kind.PLAN, own_plan=True),
        tasks=of_kind(documents, Kind.TASK),
        closed=of_kind(documents, Kind.CLOSED),
        known={r.id: r for r in requirements(documents)},
        places={where: path for path in unread if (where := place(path)) is not None},
        concerns={path: set() for path in unread},
    )


def _wrong(document: Document, rule: str, message: str) -> Finding:
    """Give a finding about a document."""
    return Finding(document.path, rule, message)


def _chain_findings(index: _Index) -> list[Finding]:
    """Find a document without the one before it, and a parent that is no intent."""
    findings = []
    for spec in index.specs.values():
        if spec.slug not in index.intents and not index.hidden(
            spec.slug, Kind.INTENT, spec.slug
        ):
            findings.append(
                _wrong(spec, "chain", "a spec needs its intent.md beside it")
            )
    for plan in index.plans.values():
        if plan.slug not in index.specs and not index.hidden(
            plan.slug, Kind.SPEC, plan.slug
        ):
            findings.append(_wrong(plan, "chain", "a plan needs its spec.md beside it"))
    for closed in index.closed:
        if closed.slug not in index.intents and not index.hidden(
            closed.slug, Kind.INTENT, closed.slug
        ):
            findings.append(
                _wrong(closed, "chain", "a closed.md needs its intent.md beside it")
            )
        if not filled(line.strip() for line in closed.sections.get(_WHY, ())):
            findings.append(
                _wrong(
                    closed,
                    "why",
                    f"a closing says why the intent is ended: write the reason under "
                    f"'## {_WHY}', in place of the template's placeholder",
                )
            )
    for intent in index.intents.values():
        parent = intent.meta.get("parent")
        if (
            parent is not None
            and parent not in index.intents
            and not (
                isinstance(parent, str)
                and index.hidden(intent.slug, Kind.INTENT, parent)
            )
        ):
            findings.append(
                _wrong(intent, "parent", f"parent '{parent}' is not an intent here")
            )
    return findings


def _ending_findings(index: _Index) -> list[Finding]:
    """Find what is wrong with what specs replace and retire."""
    findings = []
    replacers: dict[str, list[str]] = {}
    for spec in index.specs.values():
        for item in spec.items:
            if item.mark is Mark.REQUIREMENT and "replaces" in item.props:
                target = qualify(spec.slug, item.props["replaces"])
                replacers.setdefault(target, []).append(label(item))
                if index.unknown(spec.slug, target):
                    findings.append(
                        _wrong(
                            spec,
                            "replaces",
                            f"{label(item)} replaces {target}, which no spec has",
                        )
                    )
        for ref in listed(spec, "retires"):
            if index.unknown(spec.slug, qualify(spec.slug, ref)):
                target = qualify(spec.slug, ref)
                findings.append(
                    _wrong(spec, "retires", f"retires {target}, which no spec has")
                )
    for target, by in replacers.items():
        owner = index.specs.get(intent_of(target))
        if owner is None or target not in index.known:
            continue
        if len(by) > 1:
            findings.append(
                _wrong(
                    owner,
                    "replaces",
                    f"{target} is replaced {len(by)} times; one requirement replaces "
                    "it, and a later one replaces that",
                )
            )
        if index.known[target].retired_by:
            findings.append(
                _wrong(owner, "replaces", f"{target} is both replaced and retired")
            )
    replaces = {id: r.replaces for id, r in index.known.items()}
    for cycle in _replacement_cycles(replaces):
        if len(cycle) == 1:
            message = f"{cycle[0]} replaces itself"
        else:
            message = f"{', '.join(cycle)} replace each other in a cycle"
        for slug in dict.fromkeys(intent_of(id) for id in cycle):
            findings.append(_wrong(index.specs[slug], "replaces", message))
    return findings


def _spec_findings(index: _Index) -> list[Finding]:
    """Find a question or a constraint of an intent that its spec does not answer."""
    findings = []
    for intent in index.intents.values():
        spec = index.specs.get(intent.slug)
        if spec is None:
            continue
        answers = {
            item.number: item.props.get("answer")
            for item in spec.items
            if item.mark is Mark.QUESTION
        }
        for question in intent.items:
            if answers.get(question.number) not in _ANSWERS:
                name = label(question)
                findings.append(
                    _wrong(
                        spec,
                        "questions",
                        f"the intent's {name} must appear here as '### {name}: ...' "
                        "with '- answer: answered' or '- answer: carried'",
                    )
                )
        rows = table_rows(spec.sections.get(CONSTRAINTS_MET, ()))
        met = {_plain(row[0]) for row in rows}
        for constraint in filled(
            constraint_items(intent.sections.get(CONSTRAINTS, ()))
        ):
            if _plain(constraint) not in met:
                findings.append(
                    _wrong(
                        spec,
                        "constraints",
                        f'the intent\'s constraint "{constraint}" has no row under '
                        f"'## {CONSTRAINTS_MET}'; a spec says how each one is met, "
                        f"as '| {constraint} | what meets it |'",
                    )
                )
    return findings


def _step_findings(index: _Index) -> list[Finding]:
    """Find a plan step that cites nothing, and a task's plan with no task."""
    findings = []
    for plan in (*index.plans.values(), *index.task_plans):
        for step in plan.items:
            for ref in step_delivers(plan, step):
                if index.unknown(plan.slug, ref):
                    findings.append(
                        _wrong(
                            plan,
                            "delivers",
                            f"{label(step)} delivers {ref}, which no spec has",
                        )
                    )
            child = step.props.get("intent")
            if child is None:
                continue
            if (
                child not in index.intents
                or index.intents[child].meta.get("parent") != plan.slug
            ) and not index.hidden(plan.slug, Kind.INTENT, child):
                findings.append(
                    _wrong(
                        plan,
                        "child",
                        f"{label(step)} hands over to intent '{child}', which must "
                        f"exist and name '{plan.slug}' as its parent",
                    )
                )
    for plan in index.task_plans:
        if not any(
            t.slug == plan.slug and t.task == plan.task for t in index.tasks
        ) and not index.hidden(plan.slug, Kind.TASK, plan.slug, plan.task):
            findings.append(
                _wrong(plan, "chain", "a task's plan needs its task.md beside it")
            )
    return findings


def _task_findings(index: _Index) -> list[Finding]:
    """Find what is wrong with what each task cites, and tasks that wait in a ring."""
    findings = []
    for task in index.tasks:
        plan = index.plans.get(task.slug)
        siblings = {t.task for t in index.tasks if t.slug == task.slug}
        step = task.meta.get("step")
        if plan is None:
            if not index.hidden(task.slug, Kind.PLAN, task.slug):
                findings.append(
                    _wrong(
                        task,
                        "chain",
                        "a task needs the intent's plan.md to be cut from",
                    )
                )
        elif step not in {str(item.number) for item in plan.items}:
            findings.append(
                _wrong(task, "step", f"step '{step}' is not a step of {plan.path}")
            )
        for ref in listed(task, "delivers"):
            if index.unknown(task.slug, qualify(task.slug, ref)):
                target = qualify(task.slug, ref)
                findings.append(
                    _wrong(task, "delivers", f"delivers {target}, which no spec has")
                )
        for other in listed(task, "depends"):
            if (other not in siblings or other == task.task) and not index.hidden(
                task.slug, Kind.TASK, task.slug, other
            ):
                findings.append(
                    _wrong(
                        task,
                        "depends",
                        f"depends on '{other}', which is not another task of this "
                        "intent",
                    )
                )
    for slug in dict.fromkeys(task.slug for task in index.tasks):
        mine = {
            task.task: task
            for task in index.tasks
            if task.slug == slug and task.task is not None
        }
        waits = {name: listed(task, "depends") for name, task in mine.items()}
        for group in _cycles(waits):
            findings.append(
                _wrong(
                    mine[group[0]],
                    "depends",
                    f"{', '.join(group)} wait on each other: their depends make "
                    "a cycle",
                )
            )
    return findings


def _coverage_findings(index: _Index) -> list[Finding]:
    """Find a requirement no step delivers, and a step no task was cut from."""
    findings = []
    for plan in index.plans.values():
        planned = {ref for step in plan.items for ref in step_delivers(plan, step)}
        for id, requirement in index.known.items():
            if (
                requirement.standing is Standing.IN_FORCE
                and intent_of(id) == plan.slug
                and id not in planned
            ):
                findings.append(_wrong(plan, "coverage", f"no step delivers {id}"))
        mine = [task for task in index.tasks if task.slug == plan.slug]
        if not mine:
            continue
        cut = {task.meta.get("step") for task in mine}
        # An unread task may have been cut from any step of its intent.
        unread_tasks = [
            task
            for kind, slug, task in index.places
            if kind is Kind.TASK and slug == plan.slug
        ]
        for step in plan.items:
            if str(step.number) not in cut and "intent" not in step.props:
                if unread_tasks:
                    for task in unread_tasks:
                        index.hidden(plan.slug, Kind.TASK, plan.slug, task)
                    continue
                findings.append(
                    _wrong(
                        plan,
                        "coverage",
                        f"no task was cut from {label(step)}, and it hands over to no "
                        "child intent",
                    )
                )
    return findings


def lint(
    documents: Sequence[Document],
    declared: Sequence[Policy] | None = None,
    skills: Collection[str] | None = None,
    unreadable: Iterable[tuple[str, str]] = (),
) -> tuple[Finding, ...]:
    """Find a broken chain, a citation of nothing, and what nothing answers.

    With `declared`, the policies the repository declares, find too what is wrong
    with the names in specs, and with `skills`, the names of the repository's
    skills, a policy whose skill is missing. None checks nothing, while an empty
    `declared` makes every name in a spec's `policies` a finding.

    `unreadable` holds `(path from root, reason)` for each entry that could not be
    read. Each is a finding, given first, but for a dangling lock file. No rule
    between documents says that such a document is missing, or anything in it.
    """
    unread = {
        path: reason
        for path, reason in unreadable
        if not (reason == _DANGLING and PurePosixPath(path).name.startswith(_LOCK))
    }
    index = _index(documents, unread)
    findings = [
        *_chain_findings(index),
        *_ending_findings(index),
        *_spec_findings(index),
        *_step_findings(index),
        *_task_findings(index),
        *_coverage_findings(index),
    ]
    if declared is not None:
        findings += _policy_findings(documents, declared, skills)
    # Built after every rule has run, so that `concerns` is complete.
    entries = (
        Finding(
            path,
            "unreadable",
            f"cannot be read: {_UNREAD.get(reason, reason)}",
            tuple(sorted(index.concerns[path])),
        )
        for path, reason in unread.items()
    )
    return (*entries, *findings)


def library(
    texts: Iterable[tuple[str, str]],
    declared: Sequence[Policy] | None = None,
    skills: Collection[str] | None = None,
    unreadable: Iterable[tuple[str, str]] = (),
) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Build every document from `(path, text)` pairs, with everything wrong.

    The findings are those inside each document, then those between them.
    `declared`, `skills` and `unreadable` are as `lint` takes them.
    """
    documents = []
    findings: list[Finding] = []
    for path, text in texts:
        document, problems = parse(path, text)
        findings += problems
        if document is not None:
            documents.append(document)
    between = lint(documents, declared, skills, unreadable)
    return tuple(documents), (*findings, *between)


def library_under_policies(
    texts: Iterable[tuple[str, str]],
    listed_text: str | None,
    skills: Collection[str],
    unreadable: Iterable[tuple[str, str]] = (),
    list_undecodable: bool = False,
) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Build the library and judge it against the text of the policy list.

    `listed_text` is None when there is no list, which declares no policy. A list
    that cannot be read is reported, and no name is judged against it.
    """
    declared, problems = policies(listed_text, list_undecodable)
    documents, findings = library(
        texts, None if problems else declared, skills, unreadable
    )
    return documents, (*findings, *problems)


def about(findings: Iterable[Finding], slug: str) -> tuple[Finding, ...]:
    """Pick what concerns one intent: its own documents and the policy list.

    An unread document of another intent is one when a finding about this intent
    was left out because of it.
    """
    return tuple(
        f
        for f in findings
        if f.path.startswith(f"intent/{slug}/")
        or f.path == POLICY_LIST
        or slug in f.concerns
    )


def known_slugs(
    documents: Iterable[Document], findings: Iterable[Finding]
) -> tuple[str, ...]:
    """Name each intent with a document here, whether or not it could be read."""
    unread = (PurePosixPath(f.path).parts for f in findings if f.rule == "unreadable")
    return tuple(
        sorted({d.slug for d in documents} | {p[1] for p in unread if len(p) > 2})
    )


def unreadable_of(findings: Iterable[Finding], slug: str) -> tuple[str, ...]:
    """Name the documents of one intent that could not be read.

    An entry at a path that is no document's is not one of them.
    """
    return tuple(
        f.path
        for f in findings
        if f.rule == "unreadable"
        and (where := place(f.path)) is not None
        and where[1] == slug
    )
