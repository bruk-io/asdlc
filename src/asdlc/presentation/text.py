"""What a person or a script reads on stdout: one record per line, tab-separated.

No header and no alignment, so the bytes are the same piped or not.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from asdlc.domain.documents import Document, Finding
from asdlc.domain.evals import Case, Outcome, Suite
from asdlc.domain.guard import Ruling
from asdlc.domain.measures import Change, Measure, Unit
from asdlc.domain.policies import Policy
from asdlc.domain.requirements import Progress, Requirement, Standing
from asdlc.domain.review import Item, Opening
from asdlc.domain.tasks import Intent, Pull, Task


def state(requirement: Requirement) -> str:
    """Say where a requirement stands in one word or two."""
    if requirement.progress is Progress.NOT_ACCEPTED:
        return requirement.progress
    if requirement.standing is Standing.IN_FORCE:
        return requirement.progress
    return requirement.standing


def finding_line(finding: Finding) -> str:
    return f"{finding.path}\t{finding.rule}\t{finding.message}"


def document_line(document: Document) -> str:
    return f"{document.path}\t{document.kind}\t{document.title}"


def links_left_out(program: str) -> str:
    """Warn that what GitHub did not answer for is shown with no link."""
    return warning(
        f"{program} did not answer for every file and pull request the document "
        "names, so some are not links"
    )


def unreadable_line(finding: Finding, ref: str | None = None) -> str:
    """Warn of a document that cannot be read, at the ref it was read at if any."""
    at = f" at {ref}" if ref else ""
    return warning(f"{finding.path}{at} {finding.message}")


def push_denied(branch: str, denied: Sequence[Ruling]) -> str:
    """Word the git hook's refusal of a branch that changes files it may not."""
    head = (
        f"asdlc guard: the branch '{branch}' changes files it may not, so nothing "
        "was pushed."
    )
    return "\n".join([head, *(f"- {one.path}: {one.reason}" for one in denied)])


def push_unread(branch: str, sent: str, said: str) -> str:
    """Word the git hook's refusal of a ref whose changes git could not give."""
    return (
        f"asdlc guard: what '{sent}', sent to be judged as '{branch}', changes since "
        "main could not be read, so nothing was pushed. Make the branch or fetch the "
        "history first, then push as a command of its own.\n"
        f"git said: {said or 'nothing'}"
    )


def requirement_line(requirement: Requirement) -> str:
    r = requirement
    return f"{r.id}\t{state(r)}\t{r.title}"


def policy_line(policy: Policy) -> str:
    return f"{policy.name}\t{policy.owner}"


def ruling_line(ruling: Ruling) -> str:
    return f"{ruling.verdict}\t{ruling.path}\t{ruling.reason}"


def requirement_record(requirement: Requirement, chain: Sequence[Requirement]) -> str:
    """Give one requirement in full: a field per line, then its lineage oldest first."""
    r = requirement
    fields = [
        ("id", r.id),
        ("title", r.title),
        ("state", state(r)),
        ("replaces", r.replaces or ""),
        ("replaced-by", r.replaced_by or ""),
        ("retired-by", r.retired_by or ""),
        *(("step", step) for step in r.steps),
        *(("task", task) for task in r.tasks),
        *(("lineage", link.id) for link in chain),
    ]
    return "\n".join(f"{name}\t{value}" for name, value in fields)


def task_line(task: Task) -> str:
    return f"{task.id}\t{task.state}\t{task.size}\t{task.step}\t{task.title}"


def task_record(task: Task) -> str:
    """Give one task in full: a field per line."""
    fields = [
        ("id", task.id),
        ("title", task.title),
        ("state", task.state),
        ("step", task.step),
        ("size", task.size),
        ("branch", task.branch),
        ("pull-request", task.pull_request),
        ("own-plan", "yes" if task.has_plan else "no"),
        *(("delivers", ref) for ref in task.delivers),
        *(("depends", other) for other in task.depends),
    ]
    return "\n".join(f"{name}\t{value}" for name, value in fields)


def item_line(item: Item) -> str:
    return f"{item.pull.branch}\t{item.kind}\t{item.state}\t{item.pull.title}"


def opening(found: Opening) -> str:
    """Give an item in full: a field per line, then each text under a line naming it."""
    pull = found.item.pull
    fields = [
        ("branch", pull.branch),
        ("kind", found.item.kind),
        ("intent", found.item.intent),
        ("title", pull.title),
        ("state", found.item.state),
        ("commit", pull.commit),
        ("pull request", pull.link),
        *(("cannot be merged", reason) for reason in found.blocked),
        *(
            ("check", f"{check.name}\t{check.conclusion or 'not finished'}")
            for check in found.checks
        ),
        *(("finding", finding_line(one)) for one in found.findings),
        *(("other file", path) for path in found.others),
    ]
    texts = []
    for each in found.documents:
        texts.append(f"document\t{each.document.path}\n{each.text.rstrip('\n')}")
        if each.change:
            texts.append(f"change\t{each.document.path}\n{each.change.rstrip('\n')}")
    for comment in found.comments:
        when = datetime.fromtimestamp(comment.when, UTC).strftime("%Y-%m-%d %H:%M")
        texts.append(f"comment\t{comment.author}\t{when}\n{comment.text}")
    lines = "\n".join(f"{name}\t{value}" for name, value in fields)
    return "\n\n".join((lines, *texts))


def intent_line(intent: Intent) -> str:
    return f"{intent.slug}\t{intent.stage}\t{intent.parent}\t{intent.title}"


def intent_record(intent: Intent) -> str:
    """Give one intent in full: a field per line, then a line per task."""
    fields = [
        ("slug", intent.slug),
        ("title", intent.title),
        ("author", intent.author),
        ("parent", intent.parent),
        ("stage", intent.stage),
        *(("task", f"{task.id}\t{task.state}") for task in intent.tasks),
    ]
    return "\n".join(f"{name}\t{value}" for name, value in fields)


def open_pull_line(pull: Pull) -> str:
    """Name a pull request that is still open on a branch of a closing intent."""
    return f"Open pull request on {pull.branch}: {pull.link}"


def unlisted_pulls(slug: str) -> str:
    return warning(
        "the open pull requests could not be listed, so look for those of "
        f"'{slug}' yourself"
    )


def missing_folder(root: Path) -> str:
    """Say that the folder a command was to read does not exist."""
    return f"the folder {root} does not exist"


def below_top(top: Path) -> str:
    """Say that a command with no `--root` was run below the repository's top."""
    return (
        f"this folder is below the repository's top, {top}: run the command there, "
        "or give --root"
    )


def root_below_top(top: Path) -> str:
    """Say that a new command was given a `--root` below the repository's top."""
    return (
        f"--root is below the repository's top, {top}: "
        "the new commands write only there"
    )


def in_git_folder() -> str:
    """Say that a command with no `--root` was run inside git's own folder."""
    return (
        "this folder is inside git's own folder: run the command from the working "
        "tree, or give --root"
    )


def unreadable_refusal(doing: str, paths: Sequence[str]) -> str:
    """Say why a command that acts on an intent did nothing."""
    return f"cannot {doing} while these cannot be read: {', '.join(paths)}"


def error(message: str) -> str:
    return f"Error: {message}"


def warning(message: str) -> str:
    return f"Warning: {message}"


def may_be_wrong(count: int) -> str:
    """Warn that what follows was read from documents with findings."""
    return warning(
        f"{count} finding(s) in the documents, so this may be wrong. "
        "Run: asdlc document check"
    )


def merged_uncommitted(name: str, branch: str) -> str:
    """Say that git called a merge clean and committed nothing."""
    return (
        f"git merged {name} into '{branch}' without committing it, as "
        "--no-commit or --squash in its configuration does. Undo that merge "
        "and remove the setting"
    )


def kept_copies(case: str, ran: Path, clean: Path, untouched: Path) -> str:
    """Name the copies of a run that were left."""
    return (
        f"{case}: kept the run's copy {ran}, its output {ran}.jsonl, "
        f"the clean copy {clean} and the untouched one {untouched}"
    )


def amount(value: float | None, unit: Unit) -> str:
    """Word a measure's value: a duration in the largest unit that fits it."""
    if value is None:
        return "-"
    if unit is Unit.SHARE:
        return f"{value:.0%}"
    if unit is Unit.CHANGES:
        return f"{round(value, 2):g}"
    for size, name in ((86400, "d"), (3600, "h"), (60, "m")):
        if value >= size:
            return f"{value / size:.1f}{name}"
    return f"{value:.0f}s"


def measure_line(measure: Measure) -> str:
    i = measure.indicator
    said = [measure.note]
    said += [f"{name} {amount(value, measure.unit)}" for name, value in measure.parts]
    if i.stand_in:
        said.append(f"stand-in: {i.stand_in}")
    return "\t".join(
        (
            i.name,
            i.stage,
            i.kind,
            amount(measure.value, measure.unit),
            str(len(measure.basis)),
            "; ".join(filter(None, said)),
            i.title,
        )
    )


def change_line(change: Change, unit: Unit) -> str:
    day = datetime.fromtimestamp(change.when, UTC).date().isoformat()
    return f"{change.what}\t{amount(change.number, unit)}\t{day}"


def case_line(case: Case) -> str:
    first = case.prompt.strip().split("\n")[0]
    return f"{case.name}\t{case.start[:7]}\t{len(case.checks)}\t{first}"


def outcome_line(outcome: Outcome) -> str:
    why = " ".join(outcome.why.split())
    return f"{outcome.case}\t{outcome.verdict}\t${outcome.cost:.2f}\t{why}"


def suite_line(suite: Suite) -> str:
    when = datetime.fromtimestamp(suite.at, UTC).strftime("%Y-%m-%d %H:%M")
    return "\t".join(
        (
            when,
            f"{suite.rate:.0%}",
            f"{suite.passed}/{suite.asked}",
            f"${suite.cost:.2f}",
            ",".join(suite.models),
            ",".join(suite.plugins),
        )
    )
