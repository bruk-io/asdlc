from dataclasses import replace

import pytest

from asdlc.domain.build import (
    ROOM,
    Commit,
    Found,
    Outcome,
    Refused,
    Resume,
    Start,
    Stop,
    Stoppable,
    answer,
    check_lines,
    claimed,
    clipped,
    dropped,
    failed_merge,
    faults,
    fitted,
    has_start,
    held,
    leftover,
    lost_claim,
    moved,
    must_mark,
    named,
    outcome,
    plan_only,
    refusal,
    resume,
    sized,
    stand_ins,
    start,
    start_subject,
    stop,
    uncovered,
    uncreated,
    unmerged,
    unopened,
    untaken,
)
from asdlc.domain.lint import library
from asdlc.domain.tasks import Pull, State, Task

BRANCH = "task/claims/01-endpoint"
LINK = "https://example.invalid/pull/7"


def task(name: str, state: State, **changes: object) -> Task:
    fields = dict(
        id=f"claims/{name}",
        slug="claims",
        name=name,
        title=name,
        step="1",
        size="2",
        delivers=("R1",),
        depends=(),
        branch=f"task/claims/{name}",
        has_plan=False,
        state=state,
    )
    return Task(**(fields | changes))


ENDPOINT = task("01-endpoint", State.READY)
PANEL = task("02-panel", State.READY)

START = Commit("a1", "Start task claims/01-endpoint", ())
WORK = Commit("b2", "the endpoint", ("api/status.py",))


def test_the_command_lines_of_a_checks_file_leave_out_comments_and_empty_lines():
    text = "# what every task has to pass\n\njust check\n  uv run pytest -q  \n#\n"
    assert check_lines(text) == ("just check", "uv run pytest -q")


@pytest.mark.parametrize("text", [None, "", "\n\n", "# just check\n", "   \n#\n"])
def test_a_checks_file_with_no_command_line_counts_as_missing(text):
    assert check_lines(text) == ()


def pushed(flag: str, summary: str, branch: str = BRANCH) -> str:
    ref = f"refs/heads/{branch}"
    return f"To /somewhere/origin.git\n{flag}\t{ref}:{ref}\t{summary}\nDone\n"


def test_a_push_that_made_the_branch_claimed_it():
    assert claimed(pushed("*", "[new branch]"), BRANCH) is True


@pytest.mark.parametrize(
    ("flag", "summary"),
    [
        ("=", "[up to date]"),
        ("!", "[rejected] (stale info)"),
        (" ", "a1b2c3d..e4f5a6b"),
        ("+", "a1b2c3d...e4f5a6b (forced update)"),
    ],
)
def test_a_push_that_did_not_make_the_branch_claimed_nothing(flag, summary):
    assert claimed(pushed(flag, summary), BRANCH) is False


FLAGS = ["*", " ", "=", "!", "+", ""]


def answered(flag: str) -> str:
    return pushed(flag, "a summary") if flag else "To /somewhere/origin.git\nDone\n"


@pytest.mark.parametrize("flag", FLAGS)
def test_with_no_expected_commit_only_a_new_branch_is_a_claim(flag):
    assert claimed(answered(flag), BRANCH) is (flag == "*")


@pytest.mark.parametrize("flag", FLAGS)
def test_with_an_expected_commit_only_a_fast_forward_is_a_claim(flag):
    assert claimed(answered(flag), BRANCH, "abc123") is (flag == " ")


def test_a_push_that_printed_no_line_for_the_branch_claimed_nothing():
    assert claimed("", BRANCH) is False
    assert claimed("To /somewhere/origin.git\nDone\n", BRANCH) is False
    other = pushed("*", "[new branch]", "task/claims/02-panel")
    assert claimed(other, BRANCH) is False
    assert claimed(other + pushed("=", "[up to date]"), BRANCH) is False


def test_what_a_push_answered_for_a_branch_is_its_one_character():
    assert answer(pushed("*", "[new branch]"), BRANCH) == "*"
    assert answer(pushed("=", "[up to date]"), BRANCH) == "="
    assert answer(pushed("!", "[rejected] (stale info)"), BRANCH) == "!"
    assert answer("To /somewhere/origin.git\nDone\n", BRANCH) == ""
    assert answer(pushed("*", "[new branch]", "task/claims/02-panel"), BRANCH) == ""


@pytest.mark.parametrize(
    ("flag", "how"),
    [("=", "the remote had the branch already"), ("!", "the remote refused")],
)
def test_a_start_that_lost_the_claim_names_the_pull_request_of_the_one_that_won(
    flag, how
):
    theirs = Pull(BRANCH, 7, LINK, True)
    other = Pull("task/claims/02-panel", 8, "https://example.invalid/pull/8", True)
    assert lost_claim("claims/01-endpoint", flag, (other, theirs), "abc123") == (
        f"another start claimed claims/01-endpoint first, and {how} this one's "
        f"push. Its pull request: {LINK}"
    )
    none_yet = lost_claim("claims/01-endpoint", flag, (other,), "abc123")
    assert none_yet.endswith("this one's push. It has no pull request yet")


@pytest.mark.parametrize("flag", ["", " ", "+"])
def test_a_push_with_no_such_answer_is_not_put_down_to_another_start(flag):
    theirs = (Pull(BRANCH, 7, LINK, True),)
    reason = lost_claim("claims/01-endpoint", flag, theirs, None)
    assert reason == (
        f"the push did not make '{BRANCH}' on the remote, so claims/01-endpoint "
        "is not started"
    )


@pytest.mark.parametrize("held", ["", None, "abc123"])
def test_a_push_that_found_the_branch_there_is_lost_whatever_is_asked_after(held):
    reason = lost_claim("claims/01-endpoint", "=", (), held)
    assert reason.startswith("another start claimed claims/01-endpoint first")


def test_a_refused_push_that_left_no_branch_is_the_remote_refusing():
    theirs = (Pull(BRANCH, 7, LINK, True),)
    assert lost_claim("claims/01-endpoint", "!", theirs, "") == (
        f"the remote refused the push of '{BRANCH}', so claims/01-endpoint is "
        "not started"
    )


def test_a_refused_push_with_no_answer_after_does_not_blame_another_start():
    theirs = (Pull(BRANCH, 7, LINK, True),)
    assert lost_claim("claims/01-endpoint", "!", theirs, None) == (
        f"the remote refused the push of '{BRANCH}', so claims/01-endpoint is "
        "not started. The remote could not be asked about the branch, so it "
        "could not be checked whether another start claimed the task"
    )


@pytest.mark.parametrize("expected", ["", "abc123"], ids=["new", "kept"])
@pytest.mark.parametrize("flag", FLAGS)
def test_each_answer_to_a_lost_push_has_its_reason(flag, expected):
    reason = lost_claim("claims/01-endpoint", flag, (), "def456", expected)
    if flag in ("=", "!"):
        assert reason.startswith("another start claimed claims/01-endpoint first")
    else:
        assert reason.startswith(f"the push did not make '{BRANCH}' on the remote")


@pytest.mark.parametrize("held", ["abc123", ""], ids=["unmoved", "gone"])
def test_a_refused_push_of_a_kept_branch_no_start_moved_is_the_remote_refusing(held):
    reason = lost_claim("claims/01-endpoint", "!", (), held, "abc123")
    assert reason == (
        f"the remote refused the push of '{BRANCH}', so claims/01-endpoint is "
        "not started"
    )


def test_a_start_whose_pull_request_could_not_be_opened_says_what_became_of_it():
    undone = unopened("claims/01-endpoint", deleted=True)
    assert f"the pull request for '{BRANCH}' could not be opened" in undone
    assert "the branch is off the remote again" in undone
    assert "claims/01-endpoint is not started" in undone
    assert "--resume" not in undone

    left = unopened("claims/01-endpoint", deleted=False)
    assert f"the pull request for '{BRANCH}' could not be opened" in left
    assert "could not be deleted from the remote, so it is left there" in left
    assert "`asdlc task start --resume claims/01-endpoint` finishes the start" in left


def test_a_branch_with_nothing_or_only_its_start_commit_is_a_leftover():
    assert start_subject("claims/01-endpoint") == START.subject
    assert leftover((), "claims/01-endpoint") is True
    assert leftover((START,), "claims/01-endpoint") is True
    assert has_start((), "claims/01-endpoint") is False
    assert has_start((START,), "claims/01-endpoint") is True


@pytest.mark.parametrize(
    "commits",
    [
        (WORK,),
        (START, WORK),
        (replace(START, subject="Start task claims/02-panel"),),
        (replace(START, files=("api/status.py",)),),
    ],
)
def test_a_branch_with_anything_else_on_it_is_no_leftover(commits):
    assert leftover(commits, "claims/01-endpoint") is False


def test_a_task_that_is_ready_can_be_started():
    assert refusal("claims/01-endpoint", (ENDPOINT, PANEL)) is None
    assert refusal("claims/01-endpoint", (ENDPOINT, PANEL), on="main", held={}) is None


def test_a_task_that_waits_names_what_it_waits_for():
    done = task("01-endpoint", State.DONE)
    late = task(
        "03-export",
        State.WAITING,
        depends=("claims/01-endpoint", "claims/02-panel", "claims/00-gone"),
    )
    reason = refusal(late.id, (done, PANEL, late))
    assert reason == (
        "it is waiting for claims/02-panel, claims/00-gone, which are not done"
    )
    one = replace(late, depends=("claims/02-panel",))
    assert refusal(one.id, (done, PANEL, one)) == (
        "it is waiting for claims/02-panel, which is not done"
    )


@pytest.mark.parametrize("state", [State.CLAIMED, State.IN_REVIEW])
def test_a_started_task_gives_its_pull_request_or_says_a_resume_opens_one(state):
    with_one = replace(ENDPOINT, state=state, pull_request=LINK)
    assert (
        refusal(ENDPOINT.id, (with_one,)) == f"it is {state}. Its pull request: {LINK}"
    )
    reason = refusal(ENDPOINT.id, (replace(ENDPOINT, state=state),))
    assert f"it is {state} and has no pull request" in reason
    assert "`asdlc task start --resume claims/01-endpoint` opens one" in reason


def test_a_task_that_is_done_is_not_started_again():
    reason = refusal(ENDPOINT.id, (replace(ENDPOINT, state=State.DONE),))
    assert reason == "it is done: its branch was merged"


def test_a_task_that_is_not_among_those_on_main_names_the_merge_it_waits_for():
    reason = refusal("claims/03-export", (ENDPOINT, PANEL))
    assert reason == "it is not on main yet. It waits for the merge of 'tasks/claims'"


@pytest.mark.parametrize("resume", [False, True], ids=["start", "resume"])
def test_a_task_of_a_closed_intent_is_neither_started_nor_resumed(resume):
    closed = replace(ENDPOINT, state=State.CLOSED, pull_request=LINK)
    assert refusal(closed.id, (closed,), resume=resume) == (
        "its intent 'claims' is closed"
    )


def test_a_checkout_on_the_branch_of_another_task_that_is_claimed_is_refused():
    building = replace(ENDPOINT, state=State.CLAIMED, pull_request=LINK)
    reason = refusal(PANEL.id, (building, PANEL), on=BRANCH)
    assert f"this checkout is on '{BRANCH}'" in reason
    assert "claims/01-endpoint is being built" in reason
    assert "Switch to another branch" in reason
    assert "another worktree" in reason


@pytest.mark.parametrize("state", [State.READY, State.IN_REVIEW, State.DONE])
def test_a_checkout_on_the_branch_of_a_task_in_any_other_state_is_not(state):
    there = replace(ENDPOINT, state=state)
    assert refusal(PANEL.id, (there, PANEL), on=BRANCH) is None


def test_a_checkout_on_the_tasks_own_branch_gets_the_reason_for_its_state():
    mine = replace(ENDPOINT, state=State.CLAIMED, pull_request=LINK)
    assert refusal(ENDPOINT.id, (mine,), on=BRANCH) == (
        f"it is claimed. Its pull request: {LINK}"
    )
    assert refusal(ENDPOINT.id, (ENDPOINT,), on=BRANCH) is None


def test_a_branch_another_worktree_holds_is_refused_with_that_worktree():
    held = {BRANCH: "/work/trees/one", "main": "/work/claims"}
    reason = refusal(ENDPOINT.id, (ENDPOINT, PANEL), on="main", held=held)
    assert reason == (
        f"its branch '{BRANCH}' is checked out in another worktree: /work/trees/one"
    )
    assert refusal(PANEL.id, (ENDPOINT, PANEL), on="main", held=held) is None


def cut(step: int, requirement: str, title: str, depends: str = "") -> str:
    front = f"kind: task\nstep: {step}\ndelivers: [{requirement}]\n{depends}size: 2\n"
    return f"---\n{front}---\n# Task: {title}\n"


# What the remote's main holds: one intent, its spec, its plan and three tasks,
# the third of which waits for the first.
TEXTS = (
    (
        "intent/claims/intent.md",
        "---\nkind: intent\nauthor: a\n---\n# Intent: claims\n",
    ),
    (
        "intent/claims/spec.md",
        "---\nkind: spec\n---\n# Spec: claims\n### R1: a\n### R2: b\n",
    ),
    (
        "intent/claims/plan.md",
        "---\nkind: plan\n---\n# Plan: claims\n"
        "## Files that change\n- api/status.py (new)\n## Order of work\n"
        "### Step 1: the endpoint\n- delivers: R1\n"
        "### Step 2: the panel\n- delivers: R2\n",
    ),
    ("intent/claims/tasks/01-endpoint/task.md", cut(1, "R1", "the endpoint")),
    ("intent/claims/tasks/02-panel/task.md", cut(2, "R2", "the panel")),
    (
        "intent/claims/tasks/03-export/task.md",
        cut(2, "R2", "the export", "depends: [01-endpoint]\n"),
    ),
)
DOCUMENTS, FINDINGS = library(TEXTS)
SUBJECT_OF_MERGE = "Merge pull request #4 from owner/task/claims/01-endpoint"
MERGED = (SUBJECT_OF_MERGE, ("api/status.py",))
PLANNED = (SUBJECT_OF_MERGE, ("intent/claims/tasks/01-endpoint/plan.md",))

# A start with nothing in its way: a remote with a main and checks, pull
# requests that can be listed, a clean checkout on main, and no branch yet.
CLEAR = Found(
    remote=True,
    main=True,
    pulls=(),
    checks="# what a task has to pass\njust check\n",
    uncommitted=(),
    unreadable=None,
    unreadable_documents=(),
    texts=TEXTS,
    branches=frozenset({"main"}),
    merges=(),
    spent=frozenset(),
    tip=None,
    cut=True,
    on="main",
    held={},
    left=None,
    behind=False,
    left_merge=False,
    stale=False,
    merging=False,
    conflicts=(),
)


def decide(id: str = "claims/01-endpoint", **changes: object) -> Start | Refused:
    return start(id, replace(CLEAR, **changes), DOCUMENTS)


def refused(decided: Start | Refused, *words: str, stop: Stop = Stop.REFUSED) -> None:
    assert isinstance(decided, Refused), decided
    assert decided.stop is stop
    for word in words:
        assert word in decided.reason, decided.reason


def test_the_documents_these_decisions_are_made_from_lint_clean():
    assert FINDINGS == ()


def test_a_ready_task_with_nothing_in_its_way_is_started_on_a_new_branch():
    decided = decide()
    assert isinstance(decided, Start)
    assert (decided.reuse, decided.started) == (False, False)
    assert (decided.task.id, decided.task.branch, decided.task.title) == (
        "claims/01-endpoint",
        BRANCH,
        "the endpoint",
    )


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"remote": False}, ["no remote named 'origin'"]),
        ({"pulls": None}, ["pull requests could not be listed", "gh"]),
        ({"checks": None}, ["has no checks", ".asdlc/checks"]),
        ({"checks": "# nothing to run yet\n\n"}, ["has no checks", ".asdlc/checks"]),
        (
            {"uncommitted": ("notes.txt", "api/status.py")},
            ["uncommitted changes: notes.txt, api/status.py"],
        ),
    ],
)
def test_what_a_start_could_not_finish_with_is_refused_whatever_the_task(
    changes, words
):
    refused(decide(**changes), *words)
    refused(decide("claims/02-panel", **changes), *words)
    refused(decide("claims/09-nothing", cut=False, **changes), *words)


def test_a_remote_with_no_main_is_no_main_to_start_from():
    refused(decide(main=False), "the remote has no main", stop=Stop.NO_MAIN)


def test_of_several_reasons_the_first_in_this_order_is_the_one_given():
    wrong = {
        "remote": False,
        "main": False,
        "pulls": None,
        "checks": None,
        "uncommitted": ("notes.txt",),
        "cut": False,
    }
    order = [
        ("remote", True, "no remote"),
        ("main", True, "no main"),
        ("pulls", (), "could not be listed"),
        ("checks", "just check\n", "no checks"),
        ("uncommitted", (), "uncommitted changes"),
    ]
    for name, mended, words in order:
        decided = decide("claims/09-nothing", **wrong)
        assert isinstance(decided, Refused)
        assert words in decided.reason
        wrong[name] = mended
    refused(decide("claims/09-nothing", **wrong), "no task", stop=Stop.NO_TASK)


def test_a_target_that_is_found_nowhere_matches_nothing():
    decided = decide("claims/09-nothing", cut=False)
    refused(
        decided,
        "no task 'claims/09-nothing'",
        "the remote's tasks/claims",
        stop=Stop.NO_TASK,
    )


def test_a_task_that_is_cut_and_not_on_main_names_the_merge_it_waits_for():
    decided = decide("claims/09-late", cut=True)
    assert decided == Refused(
        "cannot start claims/09-late: it is not on main yet. "
        "It waits for the merge of 'tasks/claims'"
    )


@pytest.mark.parametrize(
    ("id", "changes", "words"),
    [
        (
            "claims/01-endpoint",
            {"branches": frozenset({"main", BRANCH})},
            ["it is claimed and has no pull request", "--resume claims/01-endpoint"],
        ),
        (
            "claims/01-endpoint",
            {"pulls": (Pull(BRANCH, 7, LINK, True),)},
            [f"it is claimed. Its pull request: {LINK}"],
        ),
        (
            "claims/01-endpoint",
            {"pulls": (Pull(BRANCH, 7, LINK, False),)},
            [f"it is in review. Its pull request: {LINK}"],
        ),
        ("claims/01-endpoint", {"merges": (MERGED,)}, ["it is done"]),
        (
            "claims/03-export",
            {},
            ["it is waiting for claims/01-endpoint, which is not done"],
        ),
    ],
)
def test_only_a_task_that_reads_as_ready_on_the_remote_is_started(id, changes, words):
    refused(decide(id, **changes), f"cannot start {id}: ", *words)


def test_a_task_is_ready_once_what_it_waits_for_is_merged():
    decided = decide("claims/03-export", merges=(MERGED,))
    assert isinstance(decided, Start)
    assert decided.task.id == "claims/03-export"


def test_on_the_branch_of_a_task_that_is_being_built_another_is_not_started():
    building = {"on": BRANCH, "pulls": (Pull(BRANCH, 7, LINK, True),)}
    refused(
        decide("claims/02-panel", **building),
        f"this checkout is on '{BRANCH}'",
        "claims/01-endpoint is being built",
        "another worktree",
    )
    in_review = {"on": BRANCH, "pulls": (Pull(BRANCH, 7, LINK, False),)}
    assert isinstance(decide("claims/02-panel", **in_review), Start)


def test_a_task_whose_branch_another_worktree_holds_is_not_started():
    refused(
        decide(held={BRANCH: "/work/trees/one"}, left=()),
        "checked out in another worktree: /work/trees/one",
    )
    assert isinstance(decide(held={"task/claims/02-panel": "/work/trees/one"}), Start)


def test_a_branch_a_start_left_is_used_again_and_keeps_its_start_commit():
    assert decide(left=()) == replace(decide(), reuse=True, started=False)
    assert decide(left=(START,)) == replace(decide(), reuse=True, started=True)


@pytest.mark.parametrize("left", [(), (START,)], ids=["no start", "start commit"])
def test_a_stale_leftover_is_moved_to_main_and_gets_a_new_start_commit(left):
    moved = replace(decide(), reuse=True, stale=True, started=False)
    assert decide(left=left, stale=True) == moved


@pytest.mark.parametrize("left", [(), (START,)], ids=["no start", "start commit"])
def test_a_leftover_that_holds_all_of_main_is_not_moved(left):
    decided = decide(left=left, stale=False)
    assert isinstance(decided, Start)
    assert (decided.reuse, decided.stale) == (True, False)


@pytest.mark.parametrize(("left", "count"), [((WORK,), 1), ((START, WORK), 2)])
def test_a_local_branch_with_work_on_it_is_not_used_and_is_named(left, count):
    refused(
        decide(left=left),
        f"a local branch '{BRANCH}' holds {count} commit(s) that no start made",
    )


@pytest.mark.parametrize("left", [(), (START,)])
def test_a_local_branch_with_a_merge_commit_is_not_used_and_is_named(left):
    refused(
        decide(left=left, left_merge=True),
        f"a local branch '{BRANCH}' holds a merge commit that the remote's main lacks",
        "Rename it or delete it first",
    )


def test_a_local_branch_does_not_make_its_task_read_as_claimed():
    assert isinstance(decide(left=(), on=BRANCH), Start)


def test_a_merge_in_progress_on_another_branch_does_not_change_what_a_start_does():
    assert decide(merging=True, conflicts=("api/status.py",)) == decide()


# A resume with nothing in its way: the task's branch is on the remote with a
# draft pull request, and this clone has no branch for it.
DRAFT = Pull(BRANCH, 7, LINK, True)
STARTED = replace(CLEAR, branches=frozenset({"main", BRANCH}), pulls=(DRAFT,))


def pick_up(id: str = "claims/01-endpoint", **changes: object) -> Resume | Refused:
    return resume(id, replace(STARTED, **changes), DOCUMENTS)


def test_a_started_task_with_no_local_branch_gets_one_at_the_remotes_commit():
    decided = pick_up()
    assert isinstance(decided, Resume)
    assert (decided.task.id, decided.task.branch) == ("claims/01-endpoint", BRANCH)
    assert (decided.reuse, decided.replace, decided.merge) == (False, True, False)
    assert decided.pull == DRAFT


@pytest.mark.parametrize("left", [(), (START,)])
def test_a_branch_a_start_left_is_replaced_by_the_remotes_and_nothing_is_merged(left):
    decided = pick_up(left=left, behind=True)
    assert isinstance(decided, Resume)
    assert (decided.reuse, decided.replace, decided.merge) == (True, True, False)


@pytest.mark.parametrize("behind", [True, False])
@pytest.mark.parametrize("left", [(), (START,)])
def test_a_local_branch_with_a_merge_commit_is_kept(left, behind):
    decided = pick_up(left=left, left_merge=True, behind=behind)
    assert isinstance(decided, Resume)
    assert (decided.reuse, decided.replace, decided.merge) == (True, False, behind)


@pytest.mark.parametrize("behind", [True, False])
def test_a_local_branch_with_work_is_kept_and_merged_into_when_the_remote_has_more(
    behind,
):
    decided = pick_up(left=(START, WORK), behind=behind)
    assert isinstance(decided, Resume)
    assert (decided.reuse, decided.replace, decided.merge) == (True, False, behind)


def test_a_resume_is_told_which_pull_request_is_the_tasks_or_that_it_has_none():
    other = Pull("task/claims/02-panel", 8, "https://example.invalid/pull/8", False)
    ready = Pull(BRANCH, 7, LINK, False)

    lost = pick_up(pulls=(other,))
    assert isinstance(lost, Resume)
    assert lost.pull is None

    in_review = pick_up(pulls=(other, ready))
    assert isinstance(in_review, Resume)
    assert in_review.pull == ready


def test_a_resume_from_the_tasks_own_branch_is_not_refused_for_being_on_it():
    assert isinstance(pick_up(on=BRANCH, left=(START, WORK)), Resume)


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"remote": False}, ["no remote named 'origin'"]),
        ({"pulls": None}, ["pull requests could not be listed", "gh"]),
        ({"checks": None}, ["has no checks", ".asdlc/checks"]),
        (
            {"uncommitted": ("notes.txt", "api/status.py")},
            ["uncommitted changes: notes.txt, api/status.py"],
        ),
    ],
)
def test_a_resume_refuses_what_a_start_could_not_finish_with(changes, words):
    refused(pick_up(**changes), *words)
    refused(pick_up("claims/09-nothing", cut=False, **changes), *words)


def test_a_resume_with_no_main_on_the_remote_has_no_main_to_read():
    refused(pick_up(main=False), "the remote has no main", stop=Stop.NO_MAIN)


def test_a_resume_of_a_target_found_nowhere_matches_nothing():
    refused(
        pick_up("claims/09-nothing", cut=False),
        "no task 'claims/09-nothing'",
        stop=Stop.NO_TASK,
    )


@pytest.mark.parametrize(
    ("id", "changes", "words"),
    [
        (
            "claims/01-endpoint",
            {"branches": frozenset({"main"}), "pulls": ()},
            [
                f"it is not started: its branch '{BRANCH}' is not on the remote",
                "Start it: asdlc task start claims/01-endpoint",
            ],
        ),
        (
            "claims/03-export",
            {},
            ["it is not started: its branch 'task/claims/03-export' is not on"],
        ),
        ("claims/01-endpoint", {"merges": (MERGED,)}, ["it is done"]),
        (
            "claims/09-late",
            {"cut": True},
            ["it is not on main yet. It waits for the merge of 'tasks/claims'"],
        ),
        (
            "claims/02-panel",
            {"on": BRANCH, "branches": frozenset({"main", BRANCH, PANEL.branch})},
            [f"this checkout is on '{BRANCH}'", "claims/01-endpoint is being built"],
        ),
        (
            "claims/01-endpoint",
            {"held": {BRANCH: "/work/trees/one"}, "left": (START, WORK)},
            ["checked out in another worktree: /work/trees/one"],
        ),
    ],
)
def test_what_a_resume_refuses_and_the_reason_it_gives(id, changes, words):
    refused(pick_up(id, **changes), f"cannot resume {id}: ", *words)


def test_a_pull_request_for_a_branch_the_remote_has_not_got_is_no_start_to_resume():
    # A pull request from a fork names the fork's branch.
    decided = pick_up(branches=frozenset({"main"}))
    refused(decided, "cannot resume claims/01-endpoint: it is not started")


@pytest.mark.parametrize("state", [State.READY, State.WAITING])
def test_asked_about_a_resume_a_task_that_is_not_started_is_refused(state):
    there = replace(ENDPOINT, state=state)
    assert refusal(ENDPOINT.id, (there,), resume=True) == (
        f"it is not started: its branch '{BRANCH}' is not on the remote. "
        "Start it: asdlc task start claims/01-endpoint"
    )


@pytest.mark.parametrize("state", [State.CLAIMED, State.IN_REVIEW])
def test_asked_about_a_resume_a_started_task_is_not_refused(state):
    there = replace(ENDPOINT, state=state, pull_request=LINK)
    assert refusal(ENDPOINT.id, (there,), resume=True) is None
    assert refusal(ENDPOINT.id, (replace(there, pull_request=""),), resume=True) is None


def test_asked_about_a_resume_a_task_that_is_done_is_refused():
    there = replace(ENDPOINT, state=State.DONE)
    assert refusal(ENDPOINT.id, (there,), resume=True) == (
        "it is done: its branch was merged"
    )


# Only the task's plan was merged, and its branch was kept on the remote.
KEPT = {
    "merges": (PLANNED,),
    "branches": frozenset({"main", BRANCH}),
    "spent": frozenset({"main", BRANCH}),
    "tip": "abc123",
    "pulls": (),
}
PLAN_ALONE = (
    f"it is not started: only its plan was merged from '{BRANCH}', and the branch "
    "holds nothing that main lacks. Start it: asdlc task start claims/01-endpoint"
)


def test_a_resume_of_a_branch_that_only_a_plan_was_merged_from_is_refused():
    assert pick_up(**KEPT) == Refused(f"cannot resume claims/01-endpoint: {PLAN_ALONE}")


def test_a_stop_of_a_branch_that_only_a_plan_was_merged_from_names_a_start():
    decided = stop("claims/01-endpoint", replace(CLEAR, **KEPT), DOCUMENTS)
    assert decided == Refused(f"cannot stop claims/01-endpoint: {PLAN_ALONE}")


def test_a_task_whose_plan_alone_was_merged_is_started_though_its_branch_is_kept():
    assert isinstance(decide(**KEPT), Start)


def test_a_merge_in_progress_on_the_tasks_branch_is_answered_with_its_conflicts():
    files = ("api/status.py", "notes.txt")
    decided = pick_up(on=BRANCH, merging=True, conflicts=files, uncommitted=files)
    assert decided == Refused(
        f"a merge is in progress on '{BRANCH}', and 2 file(s) are in conflict. "
        "Resolve them, commit the merge, then run this again",
        files=files,
    )


def test_a_merge_with_no_file_left_in_conflict_is_to_be_committed():
    staged = ("api/status.py",)
    decided = pick_up(on=BRANCH, merging=True, conflicts=(), uncommitted=staged)
    assert decided == Refused(
        f"a merge is in progress on '{BRANCH}', and no file is left in conflict. "
        "Commit the merge, then run this again"
    )
    nothing_staged = pick_up(on=BRANCH, merging=True, conflicts=(), uncommitted=())
    assert nothing_staged == decided


def test_a_merge_in_progress_on_another_branch_is_an_uncommitted_change():
    files = ("api/status.py",)
    decided = pick_up(on="main", merging=True, conflicts=files, uncommitted=files)
    refused(decided, "uncommitted changes: api/status.py")
    assert decided.files == ()


def test_what_a_resume_could_not_finish_with_comes_before_a_merge_in_progress():
    decided = pick_up(on=BRANCH, merging=True, conflicts=("a.py",), checks=None)
    refused(decided, "has no checks")
    assert decided.files == ()


def test_a_merge_the_command_made_that_conflicts_says_where_it_came_from():
    reason = unmerged(BRANCH, ("api/status.py",), found=False)
    assert reason == (
        f"the remote's '{BRANCH}' did not merge into the local branch cleanly, "
        "and 1 file(s) are in conflict. Resolve them, commit the merge, then "
        "run this again"
    )
    none_left = unmerged(BRANCH, (), found=False)
    assert "and no file is left in conflict. Commit the merge" in none_left


# A stop with nothing in its way: a started task, and a checkout on its branch.
STOPPING = replace(
    CLEAR,
    pulls=(Pull(BRANCH, 7, LINK, True),),
    branches=frozenset({"main", BRANCH}),
    on=BRANCH,
)


def stopping(id: str = "claims/01-endpoint", **changes: object):
    return stop(id, replace(STOPPING, **changes), DOCUMENTS)


def test_a_started_task_is_stopped_with_the_checks_on_main():
    decided = stopping()
    assert isinstance(decided, Stoppable)
    assert (decided.task.branch, decided.pull.number) == (BRANCH, 7)
    assert decided.checks == ("just check",)


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"remote": False}, ["no remote named 'origin'"]),
        ({"pulls": None}, ["pull requests could not be listed"]),
        (
            {"pulls": (), "branches": frozenset({"main"})},
            ["not on the remote", "asdlc task start claims/01-endpoint"],
        ),
        ({"pulls": ()}, ["no open pull request", "--resume"]),
        ({"pulls": (), "merges": (MERGED,)}, ["it is done"]),
        ({"on": "main"}, ["this checkout is on 'main'"]),
        ({"on": ""}, ["on no branch"]),
        ({"uncommitted": ("api/status.py",)}, ["uncommitted", "api/status.py"]),
        ({"checks": "# none\n"}, ["has no checks"]),
    ],
)
def test_a_stop_is_refused_with_its_reason(changes, words):
    refused(stopping(**changes), *words)


def test_a_stop_of_a_task_that_is_not_on_main_matches_nothing():
    refused(stopping("claims/09-none"), "no task", stop=Stop.NO_TASK)


def test_a_stop_with_a_merge_in_progress_gives_the_files_in_conflict():
    decided = stopping(
        merging=True, conflicts=("api/status.py",), uncommitted=("api/status.py",)
    )
    refused(decided, "a merge is in progress")
    assert decided.files == ("api/status.py",)


@pytest.mark.parametrize(
    ("statuses", "left", "faults", "expected"),
    [
        ((0, 0), (), (), Outcome.READY),
        ((0, 1), (), (), Outcome.DRAFT),
        ((0,), ("api/status.py",), (), Outcome.DRAFT),
        ((0,), (), ("a rule",), Outcome.DRAFT),
    ],
)
def test_a_pull_request_is_ready_only_when_nothing_failed(
    statuses, left, faults, expected
):
    assert outcome(statuses, left, faults) is expected


def test_a_push_that_was_taken_has_no_reason():
    assert untaken(pushed(" ", "a1..b2"), BRANCH, True, "") is None


@pytest.mark.parametrize("why", ["fetch first", "non-fast-forward", "stale info"])
def test_a_push_refused_for_a_commit_the_checkout_lacks_says_to_run_again(why):
    reason = untaken(pushed("!", f"[rejected] ({why})"), BRANCH, False, "failed")
    assert "changed while the checks ran" in reason
    assert "Run this again" in reason


def test_a_push_refused_for_anything_else_gives_gits_reason():
    said = untaken(pushed("!", "[remote rejected] (no)"), BRANCH, False, "hook said no")
    assert said.endswith("was not taken: hook said no")
    silent = untaken(pushed("!", "[remote rejected] (no)"), BRANCH, True, "")
    assert silent.endswith("[remote rejected] (no)")


def test_a_push_that_answered_nothing_for_the_branch_was_not_taken():
    assert untaken("To x\nDone\n", BRANCH, True, "") is not None


def test_checks_count_only_when_the_branch_did_not_move_under_them():
    assert moved("a1", "a1") is None
    assert "a commit was made" in moved("a1", "b2")


@pytest.mark.parametrize(
    ("result", "draft", "expected"),
    [
        (Outcome.READY, True, True),
        (Outcome.READY, False, False),
        (Outcome.DRAFT, False, True),
        (Outcome.DRAFT, True, False),
        (Outcome.READY, None, False),
        (Outcome.DRAFT, None, True),
    ],
)
def test_the_pull_request_is_changed_only_to_match_the_outcome(result, draft, expected):
    now = None if draft is None else Pull(BRANCH, 7, LINK, draft)

    assert must_mark(result, now) is expected


def test_a_branch_that_lost_the_remotes_commit_is_not_pushed():
    assert dropped(BRANCH, False) is None
    assert "would write over it" in dropped(BRANCH, True)


def test_the_longest_path_is_replaced_first():
    text = "/h/repo/.claude/worktrees/x/a.py /h/repo/b /h/c"
    said = stand_ins(text, "/h/repo/.claude/worktrees/x", "/h/repo", "/h")

    assert said == "<checkout>/a.py <repository>/b ~/c"


def test_in_the_main_checkout_it_is_the_checkout_and_no_repository():
    assert stand_ins("/h/repo/a /h", "/h/repo", "/h/repo", "/h") == "<checkout>/a ~"


def test_a_home_that_is_the_root_folder_replaces_nothing():
    assert stand_ins("/a/b", "/x", "/x", "/") == "/a/b"


def test_outputs_that_fit_are_kept_whole():
    assert fitted(["a\n", "b\n"], 100) == ("a\n", "b\n")


def test_a_long_output_is_cut_from_the_top_on_a_line_and_a_short_one_kept():
    long = "".join(f"line {n}\n" for n in range(100))
    short, cut = fitted(["ok\n", long], 80)

    assert short == "ok\n"
    assert cut.endswith("line 98\nline 99\n")
    note, _, rest = cut.partition("\n")
    assert note == f"[{100 - len(rest.splitlines())} lines cut]"
    assert len(short) + len(cut) <= 80


def test_one_line_longer_than_its_room_shows_its_end():
    (cut,) = fitted(["x" * 500 + "the end"], 100)

    note, _, rest = cut.partition("\n")
    assert note == "[0 lines cut, and the start of one]"
    assert rest.endswith("xxxthe end")
    assert len(cut) <= 100


def test_a_long_last_line_after_short_ones_shows_its_end():
    (cut,) = fitted(["a\nb\n" + "x" * 500 + "the end\n"], 100)

    note, _, rest = cut.partition("\n")
    assert note == "[2 lines cut, and the start of one]"
    assert rest.endswith("xxxthe end\n")
    assert len(cut) <= 100


def test_a_last_line_longer_than_the_room_the_note_leaves_shows_its_end():
    line = "x" * 88 + "the end"
    (cut,) = fitted(["ok\n" * 10 + line], 100)

    note, _, rest = cut.partition("\n")
    assert len(line) < 100
    assert note == "[10 lines cut, and the start of one]"
    assert rest != line
    assert line.endswith(rest)
    assert rest.endswith("the end")
    assert len(cut) <= 100


def test_a_long_line_followed_by_blank_lines_shows_its_end():
    (cut,) = fitted(["ok\n" + "x" * 500 + "the end\n" + "\n" * 200], 100)

    note, _, rest = cut.partition("\n")
    assert note == "[201 lines cut, and the start of one]"
    assert rest.endswith("xxxthe end\n")
    assert len(cut) <= 100


def test_a_short_line_followed_by_more_blank_lines_than_fit_is_shown_whole():
    (cut,) = fitted(["ok\n" + "\n" * 200], 100)

    assert cut == "[200 lines cut]\nok\n"
    assert len(cut) <= 100


def test_a_short_line_keeps_the_blank_lines_after_it_that_fit_with_it():
    (cut,) = fitted(["x" * 200 + "\nok\n" + "\n" * 5], 100)

    assert cut == "[1 lines cut]\nok\n" + "\n" * 5
    assert len(cut) <= 100


def test_several_outputs_that_share_the_room_each_show_their_end():
    short, one, two = fitted(["ok\n", "x" * 500 + "one", "y" * 500 + "two\n"], 163)

    assert short == "ok\n"
    assert one.startswith("[0 lines cut, and the start of one]\n")
    assert one.endswith("xxxone")
    assert two.startswith("[0 lines cut, and the start of one]\n")
    assert two.endswith("yyytwo\n")
    assert max(len(one), len(two)) <= 80
    assert len(short) + len(one) + len(two) <= 163


def test_a_share_too_small_for_a_character_of_the_line_holds_the_note_alone():
    room = len("[2 lines cut, and the start of one]\n") + len("\n")
    (cut,) = fitted(["ok\n" + "x" * 500 + "\n"], room)

    assert cut == "[2 lines cut]\n"
    assert len(cut) <= room


def test_a_long_commit_message_is_cut_from_its_end():
    assert clipped("why\n") == "why"
    cut = clipped("a" + "b" * 3000)
    assert (len(cut), cut[0], cut[-5:]) == (2000, "a", "[cut]")


def test_a_comment_too_long_in_any_way_keeps_its_start_and_its_end():
    assert held("short") == "short"
    cut = held("a" + "x" * 100_000 + "z")

    assert (len(cut) <= 60_000, cut[0], cut[-1]) == (True, "a", "z")
    assert "the middle of this comment is cut" in cut


OWN_PLAN = Commit("c3", "plan the panel", ("intent/claims/tasks/02-panel/plan.md",))
CODE = Commit("d4", "the panel", ("ui/panel.py",))
INTENT_PLAN = Commit("e5", "replan", ("intent/claims/plan.md",))
WITH_CODE = Commit("f6", "depart", ("intent/claims/plan.md", "ui/panel.py"))
BEGUN = Commit("a1", "Start task claims/02-panel", ())


def at_fault(size: str, *commits: Commit, has_plan: bool = False) -> list[Commit]:
    found = faults(size, has_plan, commits, "claims", "02-panel")
    return [one.commit for one in found]


@pytest.mark.parametrize(
    ("size", "commits", "expected"),
    [
        ("2", (BEGUN, CODE), []),
        ("2", (BEGUN, WITH_CODE), []),
        ("2", (BEGUN, CODE, INTENT_PLAN), [INTENT_PLAN]),
        ("8", (BEGUN, OWN_PLAN, CODE), []),
        ("8", (BEGUN, CODE, OWN_PLAN), [CODE]),
        ("8", (BEGUN,), []),
    ],
)
def test_the_commits_that_break_a_rule(size, commits, expected):
    assert at_fault(size, *commits) == expected


@pytest.mark.parametrize(
    ("has_plan", "commits", "expected"),
    [
        (False, (BEGUN, CODE), [CODE]),
        (True, (BEGUN, CODE), []),
        (True, (BEGUN, INTENT_PLAN), [INTENT_PLAN]),
        (True, (BEGUN, CODE, INTENT_PLAN), [INTENT_PLAN]),
    ],
)
def test_a_plan_on_main_lets_a_task_of_size_8_start_with_code(
    has_plan, commits, expected
):
    assert at_fault("8", *commits, has_plan=has_plan) == expected


@pytest.mark.parametrize(
    ("size", "commits", "expected"),
    [
        ("8", (BEGUN, OWN_PLAN), True),
        ("8", (BEGUN, OWN_PLAN, OWN_PLAN), True),
        ("8", (BEGUN, OWN_PLAN, CODE), False),
        ("8", (BEGUN,), False),
        ("2", (BEGUN, OWN_PLAN), False),
    ],
)
def test_a_branch_that_holds_only_the_tasks_plan(size, commits, expected):
    changed = sorted({path for one in commits for path in one.files})
    assert plan_only(size, commits, changed, "claims", "02-panel") is expected


def test_code_that_only_a_merge_commit_holds_is_not_a_plan_alone():
    changed = (*OWN_PLAN.files, "ui/panel.py")

    assert plan_only("8", (BEGUN, OWN_PLAN), changed, "claims", "02-panel") is False


def test_a_commit_at_fault_is_named_with_its_rule():
    [fault] = faults("2", False, (INTENT_PLAN,), "claims", "02-panel")

    assert named(fault).startswith("commit e5 'replan' changes the intent's plan.md")


SAID = "error: Invalid untracked files mode 'bogus'"


@pytest.mark.parametrize("said", [SAID, ""])
@pytest.mark.parametrize("decision", [decide, pick_up, stopping])
def test_a_checkout_git_cannot_read_is_refused_and_not_called_dirty(decision, said):
    decided = decision(unreadable=said)
    refused(decided, "git could not tell what is uncommitted", said)
    assert "uncommitted changes" not in decided.reason


@pytest.mark.parametrize("decision", [pick_up, stopping])
def test_a_merge_in_progress_is_answered_before_a_checkout_git_cannot_read(decision):
    decided = decision(on=BRANCH, merging=True, conflicts=("a.py",), unreadable=SAID)
    refused(decided, "a merge is in progress")
    assert decided.files == ("a.py",)


FULL = "+refs/heads/*:refs/remotes/origin/*"
MAIN_ONLY = "+refs/heads/main:refs/remotes/origin/main"
HELD = ("main", "task/claims/02-panel", "task/claims/01-endpoint")
BOTH = ("task/claims/01-endpoint", "task/claims/02-panel")


@pytest.mark.parametrize(
    ("refspecs", "alone"),
    [
        ((FULL,), ()),
        ((MAIN_ONLY,), BOTH),
        (
            (
                MAIN_ONLY,
                "+refs/heads/task/claims/01-*:refs/remotes/origin/task/claims/01-*",
            ),
            ("task/claims/02-panel",),
        ),
        (
            ("task/claims/01-endpoint:refs/remotes/origin/task/claims/01-endpoint",),
            ("task/claims/02-panel",),
        ),
        ((FULL, "^refs/heads/task/claims/02-panel"), ("task/claims/02-panel",)),
        ((FULL, "^refs/heads/task/*"), BOTH),
        (("+refs/heads/*:refs/remotes/upstream/*",), BOTH),
        (("refs/heads/task/claims/01-endpoint",), BOTH),
    ],
    ids=[
        "full clone",
        "single branch",
        "a pattern that covers some",
        "a short source",
        "a negative one",
        "a negative pattern",
        "fetched to another place",
        "no destination",
    ],
)
def test_the_task_branches_no_fetch_refspec_covers(refspecs, alone):
    assert uncovered(HELD, refspecs) == alone


def test_a_branch_that_is_not_a_tasks_is_never_given():
    assert uncovered(("main", "spec/claims", "x/task/a/01-b"), (MAIN_ONLY,)) == ()


def decide_each(**changes: object):
    """Give what a start, a resume and a stop of the one task each decide."""
    return (
        ("start", decide(**changes)),
        ("resume", pick_up(**changes)),
        ("stop", stopping(**changes)),
    )


@pytest.mark.parametrize(
    "path",
    [
        "intent/claims/spec.md",
        "intent/claims/tasks/01-endpoint/task.md",
        "intent/claims/tasks/02-panel/task.md",
    ],
)
def test_an_unreadable_document_of_the_intent_refuses_a_start_resume_and_stop(path):
    texts = tuple(row for row in CLEAR.texts if row[0] != path)
    unread = ((path, "not-utf-8"),)

    for doing, decided in decide_each(texts=texts, unreadable_documents=unread):
        assert decided == Refused(
            f"cannot {doing} claims/01-endpoint while these cannot be read on "
            f"the remote's main: {path}"
        )


@pytest.mark.parametrize("path", ["intent/other/spec.md", "intent/claims/notes.md"])
def test_an_unreadable_file_that_is_no_document_of_the_intent_refuses_nothing(path):
    unread = ((path, "not-utf-8"),)

    assert decide_each(unreadable_documents=unread) == decide_each()


def test_an_unreadable_document_is_asked_after_the_remote_and_its_main():
    unread = (("intent/claims/spec.md", "not-utf-8"),)

    for changes in ({"remote": False}, {"main": False}):
        with_one = decide_each(unreadable_documents=unread, **changes)
        assert with_one == decide_each(**changes)


PLAN_MERGE = (
    f"Merge pull request #4 from owner/{BRANCH}",
    ("intent/claims/tasks/01-endpoint/plan.md",),
)


def test_a_start_of_a_kept_branch_expects_it_where_it_was_read():
    decided = decide(
        merges=(PLAN_MERGE,),
        branches=frozenset({"main", BRANCH}),
        spent=frozenset({"main", BRANCH}),
        tip="abc123",
    )
    assert isinstance(decided, Start)
    assert decided.expected == "abc123"


@pytest.mark.parametrize(
    "changes",
    [
        {},
        # The old branch is left here alone: the remote's was deleted.
        {"merges": (PLAN_MERGE,), "spent": frozenset({"main", BRANCH})},
        {"merges": (PLAN_MERGE,)},
    ],
    ids=["never started", "left here", "deleted"],
)
def test_a_start_of_a_branch_the_remote_has_not_expects_to_make_it(changes):
    decided = decide(**changes)
    assert isinstance(decided, Start)
    assert decided.expected == ""


@pytest.mark.parametrize(
    ("said", "expected"),
    [
        ("error: unable to create file api/a.py: Permission denied\n", True),
        ("error: unable to create symlink api/a: Permission denied\n", True),
        ("fatal: cannot create directory at 'api/a': Permission denied\n", False),
        ("", False),
    ],
    ids=["file", "symlink", "directory", "nothing said"],
)
def test_git_could_not_create_a_file_or_a_link_when_it_says_so(said, expected):
    assert uncreated(said) is expected


@pytest.mark.parametrize(
    ("paths", "said", "ending"),
    [
        ((), None, "draft, and nothing is left uncommitted"),
        (
            ("api/keep", "other.py"),
            None,
            "draft, and these are left uncommitted:\n  api/keep\n  other.py",
        ),
        (
            (),
            "fatal: bad index",
            "draft. git could not say what is left uncommitted: fatal: bad index",
        ),
    ],
    ids=["no path", "several", "unreadable"],
)
def test_the_reason_for_a_merge_that_could_not_create_a_file(paths, said, ending):
    reason = failed_merge(BRANCH, "error: unable to create file a", paths, said)

    assert reason.startswith("git could not create a file as it merged")
    assert BRANCH in reason
    assert reason.endswith(ending)


@pytest.mark.parametrize(
    ("printed", "opening"),
    [
        ("error: unable to create symlink a", "git could not create a file"),
        ("fatal: cannot create directory at 'a'", "git could not create a folder"),
        ("error: cannot create submodule directory a", "git could not create a folder"),
        ("Committer identity unknown\n", "git does not know who is committing"),
        ("error: would be overwritten by merge", "git would not merge"),
        ("", "git would not merge"),
    ],
    ids=["link", "folder", "submodule", "identity", "other", "silent"],
)
def test_what_git_printed_chooses_the_reason_for_a_failed_merge(printed, opening):
    reason = failed_merge(BRANCH, printed, ("a",), None)

    assert reason.startswith(opening)
    assert ("user.name" in reason) == ("identity" in printed)
    assert reason.endswith("left a draft, and these are left uncommitted:\n  a")


def test_what_was_read_for_a_start_cannot_be_changed_afterwards():
    held = {"task/claims/01-endpoint": "/elsewhere"}
    found = replace(CLEAR, held=held)
    held.clear()

    assert found.held == {"task/claims/01-endpoint": "/elsewhere"}


def test_a_comments_outputs_get_the_room_the_rest_of_it_leaves():
    def worded(outputs):
        return "rest " * 100 + "".join(f"{out}\n" for out in outputs)

    comment = sized(["x " * ROOM], worded)

    assert ROOM - 100 < len(comment) <= ROOM
    assert "the middle of this comment is cut" not in comment
