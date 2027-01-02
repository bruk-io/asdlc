"""The `--json` shapes. Full identifiers, and fields are only ever added."""

from collections.abc import Sequence

from asdlc.domain.documents import Document, Finding
from asdlc.domain.evals import Case, Outcome, Suite
from asdlc.domain.guard import Ruling
from asdlc.domain.marks import Span
from asdlc.domain.measures import Change, Measure
from asdlc.domain.policies import Policy
from asdlc.domain.requirements import Requirement
from asdlc.domain.review import Item, Opening
from asdlc.domain.tasks import Intent, Task
from asdlc.presentation.text import state


def version(found: str) -> dict[str, str]:
    return {"version": found}


def started(branch: str, link: str) -> dict[str, str]:
    return {"branch": branch, "pull_request": link}


def stopped(link: str, word: str) -> dict[str, str]:
    return {"pull_request": link, "outcome": word}


def finding(found: Finding) -> dict[str, str]:
    return {"path": found.path, "rule": found.rule, "message": found.message}


def document(found: Document) -> dict[str, object]:
    return {
        "path": found.path,
        "kind": found.kind,
        "intent": found.slug,
        "task": found.task,
        "title": found.title,
    }


def span(found: Span) -> dict[str, object]:
    """Give a span. Its places count characters, as Unicode code points."""
    to = found.target
    return {
        "start": found.start,
        "end": found.end,
        "kind": found.sort,
        "target": None
        if to is None
        else {
            "document": to.document or None,
            "heading": to.heading or None,
            "url": to.url or None,
        },
    }


def document_in_full(
    found: Document, text: str, spans: Sequence[Span]
) -> dict[str, object]:
    return document(found) | {"text": text, "spans": [span(one) for one in spans]}


def policy(found: Policy) -> dict[str, str]:
    return {"name": found.name, "owner": found.owner}


def ruling(found: Ruling) -> dict[str, str]:
    return {"path": found.path, "verdict": found.verdict, "reason": found.reason}


def requirement(found: Requirement) -> dict[str, object]:
    return {
        "id": found.id,
        "title": found.title,
        "state": state(found),
        "standing": found.standing,
        "progress": found.progress,
        "replaces": found.replaces,
        "replaced_by": found.replaced_by,
        "retired_by": found.retired_by,
        "steps": list(found.steps),
        "tasks": list(found.tasks),
    }


def requirement_in_full(
    found: Requirement, chain: Sequence[Requirement]
) -> dict[str, object]:
    return requirement(found) | {"lineage": [link.id for link in chain]}


def task(found: Task) -> dict[str, object]:
    return {
        "id": found.id,
        "title": found.title,
        "state": found.state,
        "step": found.step,
        "size": found.size,
        "branch": found.branch,
        "pull_request": found.pull_request or None,
        "own_plan": found.has_plan,
        "delivers": list(found.delivers),
        "depends": list(found.depends),
    }


def intent(found: Intent) -> dict[str, object]:
    return {
        "slug": found.slug,
        "title": found.title,
        "author": found.author,
        "parent": found.parent or None,
        "stage": found.stage,
        "tasks": [{"id": t.id, "state": t.state} for t in found.tasks],
    }


def item(found: Item) -> dict[str, object]:
    pull = found.pull
    return {
        "branch": pull.branch,
        "kind": found.kind,
        "intent": found.intent,
        "title": pull.title,
        "state": found.state,
        "commit": pull.commit,
        "draft": pull.draft,
        "fork": pull.fork,
        "number": pull.number,
        "pull_request": pull.link,
    }


def answered(found: Item, back: bool, merge: str) -> dict[str, object]:
    """Say what a person answered: the commit sent back, or the merge, if either."""
    return {
        "branch": found.pull.branch,
        "pull_request": found.pull.link,
        "sent_back": found.pull.commit if back else None,
        "merge": merge or None,
    }


def opening(found: Opening) -> dict[str, object]:
    return item(found.item) | {
        "blocked": list(found.blocked),
        "documents": [
            document_in_full(one.document, one.text, one.spans)
            | {"change": one.change or None}
            for one in found.documents
        ],
        "other_files": list(found.others),
        "findings": [finding(one) for one in found.findings],
        "checks": [
            {"name": one.name, "conclusion": one.conclusion or None}
            for one in found.checks
        ],
        "comments": [
            {
                "author": one.author,
                "when": one.when,
                "text": one.text,
                "link": one.link,
            }
            for one in found.comments
        ],
    }


def measure(found: Measure) -> dict[str, object]:
    i = found.indicator
    return {
        "name": i.name,
        "stage": i.stage,
        "kind": i.kind,
        "title": i.title,
        "value": found.value,
        "unit": found.unit,
        "count": len(found.basis),
        "note": found.note,
        "parts": dict(found.parts),
        "stand_in": i.stand_in,
    }


def change(found: Change) -> dict[str, object]:
    return {"what": found.what, "number": found.number, "when": found.when}


def case(found: Case) -> dict[str, object]:
    return {
        "name": found.name,
        "from": found.start,
        "prompt": found.prompt,
        "checks": list(found.checks),
        "may_change": list(found.may_change),
        "graded_at": found.graded_at,
        "grading": list(found.grading),
        "allow": list(found.allow),
    }


def outcome(found: Outcome) -> dict[str, object]:
    return {
        "case": found.case,
        "verdict": found.verdict,
        "cost": found.cost,
        "why": found.why,
        "model": found.model,
    }


def suite(found: Suite) -> dict[str, object]:
    return {
        "at": found.at,
        "passed": found.passed,
        "asked": found.asked,
        "rate": found.rate,
        "cost": found.cost,
        "models": list(found.models),
        "plugin_versions": list(found.plugins),
    }
