"""What is wrong between documents, and the library that holds them all."""

from collections.abc import Collection, Iterable, Mapping, Sequence

from asdlc.domain.documents import (
    CONSTRAINTS,
    CONSTRAINTS_MET,
    Document,
    Finding,
    Kind,
    Mark,
    constraint_items,
    filled,
    label,
    listed,
    of_kind,
    parse,
    qualify,
    step_delivers,
    table_rows,
)
from asdlc.domain.policies import PATH as POLICY_LIST
from asdlc.domain.policies import Policy, policies
from asdlc.domain.requirements import Standing, requirements

_ANSWERS = ("answered", "carried")
_WHY = "Why"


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


def lint(
    documents: Sequence[Document],
    declared: Sequence[Policy] | None = None,
    skills: Collection[str] | None = None,
) -> tuple[Finding, ...]:
    """Find a broken chain, a citation of nothing, and what nothing answers.

    With `declared`, the policies the repository declares, find too what is wrong
    with the names in specs, and with `skills`, the names of the repository's
    skills, a policy whose skill is missing. None checks nothing, while an empty
    `declared` makes every name in a spec's `policies` a finding.
    """
    findings: list[Finding] = []
    intents = {d.slug: d for d in of_kind(documents, Kind.INTENT)}
    specs = {d.slug: d for d in of_kind(documents, Kind.SPEC)}
    plans = {d.slug: d for d in of_kind(documents, Kind.PLAN)}
    task_plans = of_kind(documents, Kind.PLAN, own_plan=True)
    tasks = of_kind(documents, Kind.TASK)
    known = {r.id: r for r in requirements(documents)}

    def wrong(document: Document, rule: str, message: str) -> None:
        findings.append(Finding(document.path, rule, message))

    for spec in specs.values():
        if spec.slug not in intents:
            wrong(spec, "chain", "a spec needs its intent.md beside it")
    for plan in plans.values():
        if plan.slug not in specs:
            wrong(plan, "chain", "a plan needs its spec.md beside it")
    for closed in of_kind(documents, Kind.CLOSED):
        if closed.slug not in intents:
            wrong(closed, "chain", "a closed.md needs its intent.md beside it")
        if not filled(line.strip() for line in closed.sections.get(_WHY, ())):
            wrong(
                closed,
                "why",
                f"a closing says why the intent is ended: write the reason under "
                f"'## {_WHY}', in place of the template's placeholder",
            )
    for intent in intents.values():
        parent = intent.meta.get("parent")
        if parent is not None and parent not in intents:
            wrong(intent, "parent", f"parent '{parent}' is not an intent here")

    replacers: dict[str, list[str]] = {}
    for spec in specs.values():
        for item in spec.items:
            if item.mark is Mark.REQUIREMENT and "replaces" in item.props:
                target = qualify(spec.slug, item.props["replaces"])
                replacers.setdefault(target, []).append(label(item))
                if target not in known:
                    wrong(
                        spec,
                        "replaces",
                        f"{label(item)} replaces {target}, which no spec has",
                    )
        for ref in listed(spec, "retires"):
            if qualify(spec.slug, ref) not in known:
                target = qualify(spec.slug, ref)
                wrong(spec, "retires", f"retires {target}, which no spec has")
    for target, by in replacers.items():
        owner = specs.get(target.split(".")[0])
        if owner is None or target not in known:
            continue
        if len(by) > 1:
            wrong(
                owner,
                "replaces",
                f"{target} is replaced {len(by)} times; one requirement replaces "
                "it, and a later one replaces that",
            )
        if known[target].retired_by:
            wrong(owner, "replaces", f"{target} is both replaced and retired")
    for cycle in _replacement_cycles({id: r.replaces for id, r in known.items()}):
        if len(cycle) == 1:
            message = f"{cycle[0]} replaces itself"
        else:
            message = f"{', '.join(cycle)} replace each other in a cycle"
        # A folder name may hold a dot, and a label never does.
        for slug in dict.fromkeys(id.rpartition(".")[0] for id in cycle):
            wrong(specs[slug], "replaces", message)

    for intent in intents.values():
        spec = specs.get(intent.slug)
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
                wrong(
                    spec,
                    "questions",
                    f"the intent's {name} must appear here as '### {name}: ...' "
                    "with '- answer: answered' or '- answer: carried'",
                )
        rows = table_rows(spec.sections.get(CONSTRAINTS_MET, ()))
        met = {_plain(row[0]) for row in rows}
        for constraint in filled(
            constraint_items(intent.sections.get(CONSTRAINTS, ()))
        ):
            if _plain(constraint) not in met:
                wrong(
                    spec,
                    "constraints",
                    f'the intent\'s constraint "{constraint}" has no row under '
                    f"'## {CONSTRAINTS_MET}'; a spec says how each one is met, "
                    f"as '| {constraint} | what meets it |'",
                )

    for plan in (*plans.values(), *task_plans):
        for step in plan.items:
            for ref in step_delivers(plan, step):
                if ref not in known:
                    wrong(
                        plan,
                        "delivers",
                        f"{label(step)} delivers {ref}, which no spec has",
                    )
            child = step.props.get("intent")
            if child is None:
                continue
            if child not in intents or intents[child].meta.get("parent") != plan.slug:
                wrong(
                    plan,
                    "child",
                    f"{label(step)} hands over to intent '{child}', which must "
                    f"exist and name '{plan.slug}' as its parent",
                )
    for plan in task_plans:
        if not any(t.slug == plan.slug and t.task == plan.task for t in tasks):
            wrong(plan, "chain", "a task's plan needs its task.md beside it")

    for task in tasks:
        plan = plans.get(task.slug)
        siblings = {t.task for t in tasks if t.slug == task.slug}
        step = task.meta.get("step")
        if plan is None:
            wrong(task, "chain", "a task needs the intent's plan.md to be cut from")
        elif step not in {str(item.number) for item in plan.items}:
            wrong(task, "step", f"step '{step}' is not a step of {plan.path}")
        for ref in listed(task, "delivers"):
            if qualify(task.slug, ref) not in known:
                target = qualify(task.slug, ref)
                wrong(task, "delivers", f"delivers {target}, which no spec has")
        for other in listed(task, "depends"):
            if other not in siblings or other == task.task:
                wrong(
                    task,
                    "depends",
                    f"depends on '{other}', which is not another task of this intent",
                )
    for slug in dict.fromkeys(task.slug for task in tasks):
        mine = {task.task: task for task in tasks if task.slug == slug}
        waits = {name: listed(task, "depends") for name, task in mine.items()}
        for group in _cycles(waits):
            wrong(
                mine[group[0]],
                "depends",
                f"{', '.join(group)} wait on each other: their depends make a cycle",
            )

    for plan in plans.values():
        planned = {ref for step in plan.items for ref in step_delivers(plan, step)}
        for id, requirement in known.items():
            if (
                requirement.standing is Standing.IN_FORCE
                and id.split(".")[0] == plan.slug
                and id not in planned
            ):
                wrong(plan, "coverage", f"no step delivers {id}")
        mine = [task for task in tasks if task.slug == plan.slug]
        if not mine:
            continue
        cut = {task.meta.get("step") for task in mine}
        for step in plan.items:
            if str(step.number) not in cut and "intent" not in step.props:
                wrong(
                    plan,
                    "coverage",
                    f"no task was cut from {label(step)}, and it hands over to no "
                    "child intent",
                )
    if declared is not None:
        findings += _policy_findings(documents, declared, skills)
    return tuple(findings)


def library(
    texts: Iterable[tuple[str, str]],
    declared: Sequence[Policy] | None = None,
    skills: Collection[str] | None = None,
) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Build every document from `(path, text)` pairs, with everything wrong.

    The findings are those inside each document, then those between them.
    `declared` and `skills` are as `lint` takes them.
    """
    documents = []
    findings: list[Finding] = []
    for path, text in texts:
        document, problems = parse(path, text)
        findings += problems
        if document is not None:
            documents.append(document)
    return tuple(documents), (*findings, *lint(documents, declared, skills))


def library_under_policies(
    texts: Iterable[tuple[str, str]], listed_text: str | None, skills: Collection[str]
) -> tuple[tuple[Document, ...], tuple[Finding, ...]]:
    """Build the library and judge it against the text of the policy list.

    `listed_text` is None when there is no list, which declares no policy. A list
    that cannot be read is reported, and no name is judged against it.
    """
    declared, problems = policies(listed_text)
    documents, findings = library(texts, None if problems else declared, skills)
    return documents, (*findings, *problems)


def about(findings: Iterable[Finding], slug: str) -> tuple[Finding, ...]:
    """Pick what concerns one intent: its own documents and the policy list."""
    return tuple(
        f
        for f in findings
        if f.path.startswith(f"intent/{slug}/") or f.path == POLICY_LIST
    )
