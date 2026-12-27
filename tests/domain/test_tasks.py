from dataclasses import replace

import pytest

from asdlc.domain.lint import library
from asdlc.domain.tasks import (
    Pull,
    Stage,
    State,
    changed_intents,
    done,
    intents,
    merged_branches,
    of_intent,
    stated,
    tasks,
)

INTENT = "---\nkind: intent\nauthor: a\n---\n# Intent: claims status\n"
SPEC = "---\nkind: spec\n---\n# Spec: claims status\n### R1: one\n### R2: two\n"
PLAN = (
    "---\nkind: plan\n---\n# Plan: claims status\n"
    "## Files that change\n- a.py\n## Order of work\n"
    "### Step 1: x\n- delivers: R1\n### Step 2: y\n- delivers: R2\n"
)
FIRST = "---\nkind: task\nstep: 1\ndelivers: [R1]\nsize: 3\n---\n# Task: the endpoint\n"
SECOND = (
    "---\nkind: task\nstep: 2\ndelivers: [R2]\ndepends: [01-a]\n---\n"
    "# Task: the panel\n"
)
FILES = {
    "intent/claims/intent.md": INTENT,
    "intent/claims/spec.md": SPEC,
    "intent/claims/plan.md": PLAN,
    "intent/claims/tasks/01-a/task.md": FIRST,
    "intent/claims/tasks/02-b/task.md": SECOND,
    "intent/claims/tasks/02-b/plan.md": (
        "---\nkind: plan\n---\n## Files that change\n- b.py\n"
        "## Order of work\n### Step 1: z\n"
    ),
    "intent/claims/closed.md": (
        "---\nkind: closed\nauthor: a\n---\n# Closed: claims status\n## Why\nNo.\n"
    ),
}
OPEN = tuple(path for path in FILES if not path.endswith("closed.md"))


def documents(*paths: str):
    found, findings = library((path, FILES[path]) for path in paths or OPEN)
    assert findings == ()
    return found


def states(**facts: frozenset[str]) -> dict[str, State]:
    return {task.name: task.state for task in tasks(documents(), **facts)}


@pytest.mark.parametrize(
    ("subject", "branch"),
    [
        ("Merge pull request #12 from bruk-io/task/claims/01-a", "task/claims/01-a"),
        ("Merge pull request #3 from someone/spec/claims", "spec/claims"),
        ("Merge branch 'task/claims/02-b'", "task/claims/02-b"),
    ],
)
def test_a_merge_commit_names_the_branch_it_merged(subject, branch):
    assert merged_branches([(subject, ("app.py",))]) == {branch}


def test_other_subjects_name_no_branch():
    subjects = ["Add the endpoint", "Merge remote-tracking branch 'origin/main'", ""]
    merges = [(subject, ("app.py",)) for subject in subjects]
    assert merged_branches(merges) == frozenset()


def test_a_task_carries_what_its_document_declares():
    first, second = tasks(documents())
    assert (first.id, first.title, first.step, first.size) == (
        "claims/01-a",
        "the endpoint",
        "1",
        "3",
    )
    assert (first.delivers, first.branch, first.has_plan) == (
        ("R1",),
        "task/claims/01-a",
        False,
    )
    assert (second.depends, second.has_plan) == (("claims/01-a",), True)


def test_a_task_waits_for_what_it_depends_on():
    assert states() == {"01-a": State.READY, "02-b": State.WAITING}
    merged = frozenset({"task/claims/01-a"})
    assert states(merged=merged) == {"01-a": State.DONE, "02-b": State.READY}


def test_a_branch_claims_a_pull_request_reviews_a_merge_finishes():
    branch = frozenset({"task/claims/01-a"})
    assert states(branches=branch)["01-a"] is State.CLAIMED
    assert states(branches=branch, open_pulls=branch)["01-a"] is State.IN_REVIEW
    assert (
        states(branches=branch, open_pulls=branch, merged=branch)["01-a"] is State.DONE
    )


def test_a_task_carries_the_link_of_its_pull_request_and_none_is_empty():
    link = "https://example.invalid/pull/7"
    links = {"task/claims/01-a": link, "spec/claims": "https://example.invalid/pull/2"}
    first, second = tasks(documents(), links=links)
    assert (first.pull_request, second.pull_request) == (link, "")
    assert [task.pull_request for task in tasks(documents())] == ["", ""]


def test_a_link_does_not_change_a_state():
    branch = frozenset({"task/claims/01-a"})
    links = {"task/claims/01-a": "https://example.invalid/pull/7"}
    assert tasks(documents(), links=links)[0].state is State.READY
    assert tasks(documents(), branches=branch, links=links)[0].state is State.CLAIMED


def test_a_draft_claims_its_task_and_a_ready_pull_request_puts_it_in_review():
    link = "https://example.invalid/pull/7"
    draft = Pull("task/claims/01-a", 7, link, True)
    ready = Pull("task/claims/01-a", 7, link, False)
    nothing: frozenset[str] = frozenset()

    def first(*facts):
        task = stated(documents(), *facts, nothing)[0]
        return task.state, task.pull_request

    assert first(nothing, (), ()) == (State.READY, "")
    assert first(frozenset({"task/claims/01-a"}), (), ()) == (State.CLAIMED, "")
    assert first(nothing, (draft,), ()) == (State.CLAIMED, link)
    assert first(nothing, (ready,), ()) == (State.IN_REVIEW, link)
    merged = (("Merge pull request #7 from owner/task/claims/01-a", ("app.py",)),)
    assert first(nothing, (), merged) == (State.DONE, "")
    assert stated(documents(), nothing, (), merged, nothing)[1].state is State.READY


A_BRANCH = "task/claims/01-a"
A_MERGE = "Merge pull request #7 from owner/task/claims/01-a"
A_PLAN = "intent/claims/tasks/01-a/plan.md"


def read_with(merges, branches=(), spent=(), size="3"):
    """Give the states of the two tasks, the first one's size being `size`."""
    sized = [
        replace(one, meta={**one.meta, "size": size}) if one.task == "01-a" else one
        for one in documents()
    ]
    found = stated(sized, frozenset(branches), (), merges, frozenset(spent))
    return {task.name: task.state for task in found}


@pytest.mark.parametrize("folder", ["", "examples/one/"], ids=["top", "below"])
@pytest.mark.parametrize("size", ["1", "2", "3", "5", "8"])
def test_a_merge_of_a_tasks_plan_alone_leaves_it_not_done(folder, size):
    merges = [(A_MERGE, (folder + A_PLAN,))]
    assert read_with(merges, size=size) == {"01-a": State.READY, "02-b": State.WAITING}


@pytest.mark.parametrize(
    "files",
    [
        (),
        ("app.py",),
        ("app.py", A_PLAN),
        ("intent/claims/plan.md",),
        ("intent/claims/tasks/02-b/plan.md",),
        (f"my{A_PLAN}",),
    ],
)
def test_a_merge_of_anything_but_the_plan_alone_finishes_the_task(files):
    assert read_with([(A_MERGE, files)])["01-a"] is State.DONE


def test_a_later_merge_with_code_finishes_a_task_whose_plan_was_merged_alone():
    merges = [(A_MERGE, ("app.py",)), (A_MERGE, (A_PLAN,))]
    for given in (merges, merges[::-1]):
        done_ = read_with(given, branches=[A_BRANCH], spent=[A_BRANCH])
        assert done_["01-a"] is State.DONE


def test_after_a_plan_alone_a_task_is_ready_with_its_branch_gone_or_kept():
    merges = [(A_MERGE, (A_PLAN,))]
    assert read_with(merges)["01-a"] is State.READY
    kept = read_with(merges, branches=[A_BRANCH], spent=[A_BRANCH])
    assert kept["01-a"] is State.READY
    # A ref of it holds a commit that main lacks.
    assert read_with(merges, branches=[A_BRANCH])["01-a"] is State.CLAIMED


def test_a_branch_with_no_plan_merge_is_claimed_though_it_holds_nothing_more():
    kept = read_with([], branches=[A_BRANCH], spent=[A_BRANCH])
    assert kept["01-a"] is State.CLAIMED


def test_after_a_plan_alone_a_task_still_waits_for_what_is_not_done():
    branch = "task/claims/02-b"
    subject = f"Merge branch '{branch}'"
    merges = [(subject, ("intent/claims/tasks/02-b/plan.md",))]
    waiting = read_with(merges, branches=[branch], spent=[branch])
    assert waiting["02-b"] is State.WAITING


def test_a_claimed_task_is_claimed_even_while_it_waits():
    assert states(branches=frozenset({"task/claims/02-b"}))["02-b"] is State.CLAIMED


CLOSED = "intent/claims/closed.md"


@pytest.mark.parametrize(
    "facts",
    [
        {},  # 01-a is ready and 02-b is waiting
        {"branches": frozenset({"task/claims/01-a", "task/claims/02-b"})},
        {"open_pulls": frozenset({"task/claims/01-a", "task/claims/02-b"})},
    ],
    ids=["ready and waiting", "claimed", "in review"],
)
def test_a_task_of_a_closed_intent_that_is_not_done_is_closed(facts):
    found = tasks(documents(*FILES), **facts)
    assert {task.state for task in found} == {State.CLOSED}


def test_a_done_task_of_a_closed_intent_is_still_done():
    found = tasks(documents(*FILES), merged=frozenset({"task/claims/01-a"}))
    assert [task.state for task in found] == [State.DONE, State.CLOSED]


@pytest.mark.parametrize(
    ("paths", "merged"),
    [
        (["intent/claims/intent.md"], []),
        (list(OPEN)[:3], []),
        (list(OPEN), []),
        (list(OPEN), ["task/claims/01-a", "task/claims/02-b"]),
    ],
    ids=["intent", "plan", "tasks", "built"],
)
def test_a_closed_intent_is_closed_however_far_it_got(paths, merged):
    found = documents(*paths, CLOSED)
    (intent,) = intents(found, tasks(found, merged=frozenset(merged)))
    assert intent.stage is Stage.CLOSED


def test_the_closing_of_one_intent_leaves_another_as_it_was():
    other = library([("intent/other/closed.md", FILES[CLOSED])])[0]
    found = (*documents(), *other)
    known = tasks(found)
    assert [task.state for task in known] == [State.READY, State.WAITING]
    assert intents(found, known)[0].stage is Stage.TASKS


def test_done_is_the_ids_of_merged_tasks():
    merged = frozenset({"task/claims/01-a", "spec/claims"})
    assert done(tasks(documents(), merged=merged)) == {"claims/01-a"}


@pytest.mark.parametrize(
    ("paths", "merged", "stage"),
    [
        (["intent/claims/intent.md"], [], Stage.INTENT),
        (["intent/claims/intent.md", "intent/claims/spec.md"], [], Stage.SPEC),
        (list(OPEN)[:3], [], Stage.PLAN),
        (list(OPEN), [], Stage.TASKS),
        (list(OPEN), ["task/claims/01-a"], Stage.TASKS),
        (list(OPEN), ["task/claims/01-a", "task/claims/02-b"], Stage.BUILT),
    ],
)
def test_an_intent_is_as_far_as_its_last_document_then_its_tasks(paths, merged, stage):
    found = documents(*paths)
    (intent,) = intents(found, tasks(found, merged=frozenset(merged)))
    assert (intent.slug, intent.title, intent.author, intent.stage) == (
        "claims",
        "claims status",
        "a",
        stage,
    )


@pytest.mark.parametrize(
    "paths",
    [list(OPEN)[:1], list(OPEN)[:3]],
    ids=["intent alone", "with a plan"],
)
def test_a_changed_intent_with_no_task_is_built(paths):
    found = documents(*paths)
    (intent,) = intents(found, tasks(found), changed=frozenset({"claims"}))
    assert intent.stage is Stage.BUILT


def test_a_closed_intent_that_changed_is_closed():
    found = documents("intent/claims/intent.md", CLOSED)
    (intent,) = intents(found, tasks(found), changed=frozenset({"claims"}))
    assert intent.stage is Stage.CLOSED


@pytest.mark.parametrize(
    ("merged", "stage"),
    [
        ([], Stage.TASKS),
        (["task/claims/01-a", "task/claims/02-b"], Stage.BUILT),
    ],
    ids=["tasks not done", "tasks done"],
)
def test_a_changed_intent_with_tasks_has_the_stage_its_tasks_give(merged, stage):
    found = documents()
    known = tasks(found, merged=frozenset(merged))
    (intent,) = intents(found, known, changed=frozenset({"claims"}))
    assert intent.stage is stage


@pytest.mark.parametrize(
    "branch",
    [
        "intent/claims",
        "spec/claims",
        "plan/claims",
        "tasks/claims",
        "task/claims/01-a",
        "change/claims",
    ],
)
def test_a_pull_request_on_a_branch_that_builds_an_intent_is_its(branch):
    pull = Pull(branch, 7, "link", True)
    assert of_intent("claims", [pull]) == (pull,)
    assert of_intent("claim", [pull]) == ()


@pytest.mark.parametrize(
    "branch",
    ["close/claims", "archive/claims", "claims", "fix/claims", "task/claims"],
)
def test_a_pull_request_on_any_other_branch_is_not_an_intents(branch):
    assert of_intent("claims", [Pull(branch, 7, "link", False)]) == ()


PLAN = "intent/export/plan.md"
CODE = "src/export.py"
PULL = "Merge pull request #7 from owner/change/export"


@pytest.mark.parametrize("subject", [PULL, "Merge branch 'change/export'"])
def test_a_merged_change_with_a_file_outside_the_documents_counts(subject):
    assert changed_intents([(subject, (PLAN, CODE))]) == {"export"}


@pytest.mark.parametrize(
    "merges",
    [
        [(PULL, (PLAN,))],
        [(PULL, ())],
        [("Merge pull request #7 from owner/task/export/01-a", (CODE,))],
        [],
    ],
    ids=["the plan alone", "no file", "a task", "no merges"],
)
def test_a_merge_that_built_no_change_adds_nothing(merges):
    assert changed_intents(merges) == frozenset()


def test_the_documents_are_in_the_folder_given():
    merges = [(PULL, ("claims/intent/export/plan.md",))]
    assert changed_intents(merges, "claims/intent/") == frozenset()
    assert changed_intents([(PULL, (PLAN,))], "claims/intent/") == {"export"}
