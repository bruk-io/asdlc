import pytest

from asdlc.domain.guard import (
    Cause,
    Diffed,
    Judged,
    Lost,
    Pushed,
    PushedRef,
    PushFacts,
    Refusals,
    Stopping,
    Verdict,
    closed,
    guard,
    judged,
    judged_push,
    named_by_git,
    plan_branch,
    prerequisite,
    refusals,
    reports_missing,
    rule,
    sent,
    stopping,
    undiffed,
    unsaid,
    uses_asdlc,
    waiting,
)
from asdlc.domain.shell import push_folders, read_push

ON_MAIN = frozenset(
    {
        "intent/claims/intent.md",
        "intent/claims/spec.md",
        "intent/claims/plan.md",
        "intent/claims/tasks/01-endpoint/task.md",
        "intent/claims/tasks/02-panel/task.md",
        "intent/small/intent.md",
        "intent/small/spec.md",
    }
)
TASK = "task/claims/01-endpoint"


def verdict(branch: str, path: str) -> Verdict:
    return rule(branch, path, ON_MAIN).verdict


@pytest.mark.parametrize(
    ("branch", "own"),
    [
        ("intent/new", "intent/new/intent.md"),
        ("spec/small", "intent/small/spec.md"),
        ("plan/small", "intent/small/plan.md"),
        ("tasks/claims", "intent/claims/tasks/03-nav/task.md"),
    ],
)
def test_a_branch_that_adds_a_document_changes_only_that_document(branch, own):
    assert verdict(branch, own) is Verdict.ALLOW
    for other in (
        "src/app.py",
        "README.md",
        "intent/claims/spec.md",
        "intent/new/spec.md",
    ):
        assert verdict(branch, other) is Verdict.DENY, other


@pytest.mark.parametrize(
    ("branch", "own"),
    [
        ("spec/new", "intent/new/spec.md"),
        ("plan/new", "intent/new/plan.md"),
        ("tasks/small", "intent/small/tasks/01-a/task.md"),
        ("task/claims/03-nav", "src/nav.py"),
        ("change/new", "src/app.py"),
    ],
)
def test_a_document_waits_for_the_one_before_it_to_be_on_main(branch, own):
    ruling = rule(branch, own, ON_MAIN)
    assert ruling.verdict is Verdict.DENY
    assert "is not on main yet. Merging it is the approval" in ruling.reason


@pytest.mark.parametrize(
    "path",
    [
        "src/status.py",
        "tests/test_status.py",
        "intent/claims/tasks/01-endpoint/plan.md",
    ],
)
def test_a_task_builds_code_and_writes_its_own_plan(path):
    assert verdict(TASK, path) is Verdict.ALLOW


@pytest.mark.parametrize(
    "path", ["intent/claims/plan.md", "intent/claims/tasks/01-endpoint/task.md"]
)
def test_a_task_changing_accepted_work_is_marked(path):
    ruling = rule(TASK, path, ON_MAIN)
    assert ruling.verdict is Verdict.MARK
    assert "say why" in ruling.reason


@pytest.mark.parametrize(
    "path",
    [
        "intent/claims/spec.md",
        "intent/claims/intent.md",
        "intent/claims/tasks/02-panel/task.md",
        "intent/small/spec.md",
    ],
)
def test_a_task_cannot_change_another_document(path):
    assert verdict(TASK, path) is Verdict.DENY


def test_a_small_intent_is_built_in_one_branch_with_its_plan():
    assert verdict("change/small", "intent/small/plan.md") is Verdict.ALLOW
    assert verdict("change/small", "src/app.py") is Verdict.ALLOW
    assert verdict("change/small", "intent/small/spec.md") is Verdict.DENY


def test_any_other_branch_leaves_documents_alone():
    assert verdict("fix-typo", "src/app.py") is Verdict.ALLOW
    ruling = rule("fix-typo", "intent/claims/spec.md", ON_MAIN)
    assert ruling.verdict is Verdict.DENY
    assert "intent/<slug>, spec/<slug>, plan/<slug> or tasks/<slug>" in ruling.reason
    assert "archive/<slug>" in ruling.reason


@pytest.mark.parametrize("branch", ["fix/x", "fix-typo"])
@pytest.mark.parametrize("path", ["intent/claims/closed.md", "intent/new/intent.md"])
def test_any_other_branch_cannot_add_a_new_document(branch, path):
    assert verdict(branch, path) is Verdict.DENY


@pytest.mark.parametrize(
    "path",
    ["intent/claims/spec.md", "intent/claims/tasks/02-panel/task.md"],
)
def test_an_archive_branch_retires_accepted_work_and_it_is_marked(path):
    ruling = rule("archive/claims", path, ON_MAIN)
    assert ruling.verdict is Verdict.MARK
    assert "archives it" in ruling.reason


@pytest.mark.parametrize(
    "path", ["archive/intent/claims/spec.md", "README.md", "src/app.py"]
)
def test_an_archive_branch_changes_anything_outside_intent(path):
    assert verdict("archive/claims", path) is Verdict.ALLOW


def test_an_archive_branch_cannot_add_a_document():
    ruling = rule("archive/claims", "intent/new/intent.md", ON_MAIN)
    assert ruling.verdict is Verdict.DENY
    assert "retires documents that are on main" in ruling.reason


def test_an_archive_branch_may_retire_several_intents_at_once():
    paths = ["intent/claims/spec.md", "intent/small/spec.md", "archive/x.md"]
    assert [r.verdict for r in guard("archive/old-work", paths, ON_MAIN)] == [
        Verdict.MARK,
        Verdict.MARK,
    ]


def test_a_repository_with_no_documents_on_main_is_not_guarded():
    assert (
        rule("anything", "intent/first/intent.md", frozenset()).verdict is Verdict.ALLOW
    )


def test_guard_returns_only_what_is_not_freely_allowed():
    paths = ["src/a.py", "intent/claims/plan.md", "intent/claims/spec.md"]
    assert [(r.path, r.verdict) for r in guard(TASK, paths, ON_MAIN)] == [
        ("intent/claims/plan.md", Verdict.MARK),
        ("intent/claims/spec.md", Verdict.DENY),
    ]


@pytest.mark.parametrize(
    ("branch", "needs"),
    [
        ("intent/new", None),
        ("spec/new", "intent/new/intent.md"),
        ("plan/new", "intent/new/spec.md"),
        ("tasks/new", "intent/new/plan.md"),
        ("task/new/01-a", "intent/new/tasks/01-a/task.md"),
        ("change/new", "intent/new/spec.md"),
        ("archive/old", None),
        ("fix-typo", None),
    ],
)
def test_what_a_branch_waits_for(branch, needs):
    assert prerequisite(branch) == needs


def test_a_branch_can_start_once_what_it_waits_for_is_on_main():
    assert waiting("plan/small", ON_MAIN) is None
    assert waiting("intent/anything", frozenset()) is None
    reason = waiting("plan/new", ON_MAIN)
    assert reason.startswith("intent/new/spec.md is not on main yet.")


CLOSED = ON_MAIN | {"intent/claims/closed.md"}
BUILDING = [
    "intent/claims",
    "spec/claims",
    "plan/claims",
    "tasks/claims",
    TASK,
    "change/claims",
]


def test_a_closing_branch_adds_the_closing_and_nothing_else():
    added = rule("close/claims", "intent/claims/closed.md", ON_MAIN)
    assert added.verdict is Verdict.ALLOW


@pytest.mark.parametrize(
    "path",
    [
        "src/app.py",
        "intent/claims/intent.md",
        "intent/claims/spec.md",
        "intent/small/closed.md",
    ],
)
def test_a_closing_branch_is_denied_every_other_path(path):
    assert rule("close/claims", path, ON_MAIN).verdict is Verdict.DENY


def test_a_closing_waits_for_its_intent():
    assert "intent/new/intent.md is not on main" in waiting("close/new", ON_MAIN)
    ruling = rule("close/new", "intent/new/closed.md", ON_MAIN)
    assert ruling.verdict is Verdict.DENY
    assert "intent/new/intent.md is not on main" in ruling.reason
    assert waiting("close/claims", ON_MAIN) is None


def test_a_closing_on_main_is_not_changed_on_a_closing_branch():
    ruling = rule("close/claims", "intent/claims/closed.md", CLOSED)
    assert ruling.verdict is Verdict.DENY
    assert "is closed" in ruling.reason


def test_an_intent_is_closed_when_its_closing_is_on_main():
    assert closed("claims", ON_MAIN) is None
    assert closed("small", CLOSED) is None
    assert "the intent 'claims' is closed" in closed("claims", CLOSED)


@pytest.mark.parametrize("branch", [*BUILDING, "close/claims"])
def test_no_branch_that_works_on_a_closed_intent_can_start(branch):
    assert "is closed" in waiting(branch, CLOSED)


@pytest.mark.parametrize("branch", ["archive/claims", "fix-typo", "spec/small"])
def test_a_closing_lets_every_other_branch_start(branch):
    assert waiting(branch, CLOSED) is None


@pytest.mark.parametrize("branch", BUILDING)
@pytest.mark.parametrize(
    "path",
    [
        "src/app.py",
        "README.md",
        "intent/claims/intent.md",
        "intent/claims/spec.md",
        "intent/claims/plan.md",
        "intent/claims/closed.md",
        "intent/claims/tasks/01-endpoint/task.md",
        "intent/claims/tasks/01-endpoint/plan.md",
        "intent/claims/tasks/03-nav/task.md",
    ],
)
def test_a_branch_that_builds_a_closed_intent_is_denied_every_file(branch, path):
    ruling = rule(branch, path, CLOSED)
    assert ruling.verdict is Verdict.DENY
    assert "is closed" in ruling.reason


@pytest.mark.parametrize(
    "path",
    [
        "intent/claims/intent.md",
        "intent/claims/closed.md",
        "intent/claims/tasks/02-panel/task.md",
        "intent/claims/notes.md",
    ],
)
@pytest.mark.parametrize("branch", ["archive/claims", "archive/old-work"])
def test_an_archive_branch_changes_nothing_under_a_closed_intent(branch, path):
    ruling = rule(branch, path, CLOSED)
    assert ruling.verdict is Verdict.DENY
    assert "is closed" in ruling.reason


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("intent/small/spec.md", Verdict.MARK),
        ("intent/new/intent.md", Verdict.DENY),
        ("src/app.py", Verdict.ALLOW),
        ("archive/intent/claims/spec.md", Verdict.ALLOW),
    ],
)
def test_an_archive_branch_judges_other_paths_as_before(path, expected):
    assert rule("archive/claims", path, CLOSED) == rule("archive/claims", path, ON_MAIN)
    assert rule("archive/claims", path, CLOSED).verdict is expected


@pytest.mark.parametrize(
    ("branch", "path"),
    [
        ("spec/small", "intent/small/spec.md"),
        ("change/small", "src/app.py"),
        ("fix-typo", "src/app.py"),
        ("fix-typo", "intent/claims/spec.md"),
    ],
)
def test_a_closing_changes_no_ruling_for_another_branch(branch, path):
    assert rule(branch, path, CLOSED) == rule(branch, path, ON_MAIN)


@pytest.mark.parametrize(
    "path",
    [
        "intent/claims/intent.md",
        "intent/claims/spec.md",
        "intent/claims/plan.md",
        "intent/claims/closed.md",
        "intent/claims/tasks/01-endpoint/task.md",
        ".asdlc/checks",
        ".asdlc/evals/one/task.md",
    ],
)
def test_a_history_that_held_a_document_or_a_file_under_asdlc_uses_asdlc(path):
    assert uses_asdlc(frozenset(), frozenset({"intent/notes.txt", path})) is True


def test_any_file_under_intent_on_main_uses_asdlc():
    assert uses_asdlc(frozenset({"intent/filter.py"}), frozenset()) is True


@pytest.mark.parametrize(
    "path",
    [
        "intent/filter.py",
        "intent/intent.md",
        "intent/claims/notes.md",
        "intent/claims/intent.md.bak",
        "intent/claims/deeper/spec.md",
        "intent/claims/task.md",
        "intent/claims/tasks/01-endpoint/plan.md",
    ],
)
def test_another_file_under_intent_in_history_only_does_not_use_asdlc(path):
    assert uses_asdlc(frozenset(), frozenset({path})) is False


def test_a_repository_that_holds_and_held_nothing_does_not_use_asdlc():
    assert uses_asdlc(frozenset(), frozenset()) is False


def test_a_history_that_could_not_be_read_uses_asdlc():
    assert uses_asdlc(frozenset(), None) is True


def test_an_intents_plan_stays_on_its_change_branch():
    assert plan_branch("claims", None, "change/claims") == "change/claims"


@pytest.mark.parametrize("current", ["main", "change/small", ""])
def test_an_intents_plan_starts_its_own_branch_anywhere_else(current):
    assert plan_branch("claims", None, current) == "plan/claims"


def test_a_tasks_plan_is_on_the_tasks_branch_from_a_change_branch_too():
    branch = plan_branch("claims", "01-endpoint", "change/claims")
    assert branch == "task/claims/01-endpoint"


def test_a_failed_diff_names_the_branch_the_ref_and_what_git_printed():
    reason = undiffed("spec/claims", "origin/main", "fatal: no merge base")
    assert reason == (
        "could not work out what 'spec/claims' changes against origin/main: "
        "fatal: no merge base"
    )


def test_a_failed_diff_that_printed_nothing_is_still_told():
    assert undiffed("spec/claims", "main", "") == (
        "could not work out what 'spec/claims' changes against main: "
        "git printed nothing"
    )


@pytest.mark.parametrize(
    "ref",
    [
        PushedRef("", "", ""),
        PushedRef("v1", "", "refs/tags/v1"),
        PushedRef("refs/notes/commits", "", "refs/notes/commits"),
        PushedRef("HEAD", "spec/a", "refs/notes/x"),
    ],
    ids=["a deletion", "a tag", "a note", "a branch sent to a note"],
)
def test_a_ref_that_moves_no_branch_is_not_judged(ref):
    assert judged((ref,)) == ()


@pytest.mark.parametrize(
    ("source", "branch", "destination", "name"),
    [
        ("work", "work", "refs/heads/spec/a", "spec/a"),
        ("spec/a", "spec/a", "refs/heads/main", "spec/a"),
        ("HEAD", "spec/a", "refs/heads/main", "spec/a"),
        ("@", "spec/a", "refs/heads/main", "spec/a"),
        ("HEAD", "", "refs/heads/main", "main"),
        ("1a2b3c4", "", "refs/heads/main", "main"),
        ("main", "main", "refs/heads/main", "main"),
    ],
    ids=[
        "to another name",
        "a branch to main",
        "HEAD to main on a branch",
        "@ to main on a branch",
        "HEAD to main on a detached HEAD",
        "a commit to main",
        "main to main",
    ],
)
def test_a_ref_is_judged_under_a_name_on_its_own_diff(
    source, branch, destination, name
):
    ref = PushedRef(source, branch, destination)
    assert judged((ref,)) == (Judged(name, source),)


def test_each_branch_a_push_sends_is_judged_and_the_rest_passed_over():
    refs = (
        PushedRef("spec/a", "spec/a", "refs/heads/spec/a"),
        PushedRef("v1", "", "refs/tags/v1"),
        PushedRef("work", "work", "refs/heads/plan/a"),
    )
    assert judged(refs) == (Judged("spec/a", "spec/a"), Judged("plan/a", "work"))


@pytest.mark.parametrize(
    ("named", "used", "reported"),
    [
        (True, True, True),
        (True, False, True),
        (False, True, True),
        (False, False, False),
    ],
)
def test_a_missing_branch_is_reported_when_named_or_when_asdlc_is_used(
    named, used, reported
):
    assert reports_missing(named, used) is reported


def _facts(current="spec/a", **more):
    given = {
        "branches": frozenset({"main", "spec/a", "work"}),
        "tags": frozenset({"v1"}),
        "remote_branches": {"origin": frozenset({"main", "work", "old"})},
    }
    return PushFacts(current, **(given | more))


def _sent(line, facts):
    """Give each ref `git push <line>` sends as (source, branch, destination)."""
    refs = sent(read_push(line.split()), facts)
    return [(ref.source, ref.branch, ref.destination) for ref in refs]


def _same(*branches):
    return [_to(name, f"refs/heads/{name}") for name in branches]


def _to(branch, destination):
    """Give a local branch as it is sent: by its full ref, to `destination`."""
    return (f"refs/heads/{branch}", branch, destination)


@pytest.mark.parametrize(
    "line",
    [
        "--delete origin work",
        "-d origin work",
        "origin :old",
        "--tags",
        "--tags origin",
        "origin v1",
        "origin tags/v1",
        "origin refs/tags/v1",
        "origin tag v1",
    ],
)
def test_a_push_of_no_branch_sends_none_that_is_judged(line):
    assert judged(sent(read_push(line.split()), _facts())) == ()


def test_tags_beside_a_refspec_adds_no_branch():
    assert _sent("--tags origin work", _facts()) == _same("work")


@pytest.mark.parametrize("option", ["--all", "--branches", "--mirror"])
def test_every_local_branch_is_sent(option):
    facts = _facts(current="")
    assert _sent(f"{option} origin", facts) == _same("main", "spec/a", "work")


@pytest.mark.parametrize(
    "line", ["", "origin", "origin spec/a", "origin HEAD", "origin @", "-u origin HEAD"]
)
def test_a_push_of_the_checked_out_branch_gives_that_branch_and_name(line):
    refs = sent(read_push(line.split()), _facts())
    assert [(ref.branch, ref.destination) for ref in refs] == [
        ("spec/a", "refs/heads/spec/a")
    ]


@pytest.mark.parametrize("head", ["HEAD", "@"])
def test_head_with_no_colon_is_not_mapped(head):
    facts = _facts(
        push_default="upstream",
        branch_merge={"spec/a": "refs/heads/other"},
        remote_push={"origin": ("refs/heads/spec/a:refs/heads/mapped",)},
    )
    expected = [(head, "spec/a", "refs/heads/spec/a")]
    assert _sent(f"origin {head}", facts) == expected


@pytest.mark.parametrize("head", ["HEAD", "@"])
def test_head_as_a_configured_refspec_is_the_checked_out_branch(head):
    facts = _facts(remote_push={"origin": (head,)})
    assert _sent("", facts) == [(head, "spec/a", "refs/heads/spec/a")]
    assert _sent("", _facts(current="", remote_push={"origin": (head,)})) == []


@pytest.mark.parametrize("line", ["origin HEAD", "origin @"])
def test_head_on_a_detached_head_sends_no_branch(line):
    assert _sent(line, _facts(current="")) == []


@pytest.mark.parametrize(
    ("refspec", "destination"),
    [
        ("work:refs/notes/x", "refs/notes/x"),
        ("spec/a:work", "refs/heads/work"),
        ("spec/a:heads/work", "refs/heads/work"),
        ("v1:work", "refs/heads/work"),
        ("v1:v1", "refs/tags/v1"),
        ("v1:heads/new", "refs/tags/heads/new"),
        ("work:new", "refs/heads/new"),
        ("work:heads/new", "refs/heads/heads/new"),
        ("work:tags/new", "refs/heads/tags/new"),
        ("1a2b3c4:new", "refs/heads/new"),
    ],
    ids=[
        "under refs",
        "a branch the remote has",
        "heads/ of a branch the remote has",
        "a tag to a branch the remote has",
        "a tag",
        "a tag to heads/",
        "a new name",
        "heads/ the remote lacks",
        "tags/ the remote lacks",
        "a commit",
    ],
)
def test_a_written_destination_is_qualified_as_git_does(refspec, destination):
    [(_, _, to)] = _sent(f"origin {refspec}", _facts())
    assert to == destination


@pytest.mark.parametrize(
    ("facts", "destination"),
    [
        ({}, "refs/heads/work"),
        (
            {"remote_push": {"origin": ("refs/heads/work:refs/heads/x",)}},
            "refs/heads/x",
        ),
        (
            {"remote_push": {"origin": ("+refs/heads/*:refs/heads/z/*",)}},
            "refs/heads/z/work",
        ),
        ({"remote_push": {"origin": ("work:x",)}}, "refs/heads/work"),
        (
            {"push_default": "upstream", "branch_merge": {"work": "refs/heads/up"}},
            "refs/heads/up",
        ),
        ({"push_default": "upstream"}, "refs/heads/work"),
        ({"branch_merge": {"work": "refs/heads/up"}}, "refs/heads/work"),
        (
            {"push_default": "tracking", "branch_merge": {"work": "refs/heads/up"}},
            "refs/heads/up",
        ),
    ],
    ids=[
        "the same name",
        "mapped by the remote",
        "mapped by a pattern",
        "a short source maps nothing",
        "the upstream",
        "no upstream",
        "simple",
        "the upstream, as tracking",
    ],
)
def test_a_branch_written_by_its_name_goes_where_git_maps_it(facts, destination):
    expected = [_to("work", destination)]
    assert _sent("origin work", _facts(**facts)) == expected


@pytest.mark.parametrize(
    "facts",
    [
        {"remote_push": {"origin": ("refs/heads/work:refs/heads/mapped",)}},
        {"push_default": "upstream", "branch_merge": {"work": "refs/heads/up"}},
        {"push_default": "tracking", "branch_merge": {"work": "refs/heads/up"}},
    ],
    ids=["mapped by the remote", "the upstream", "the upstream, as tracking"],
)
def test_a_branch_written_with_a_plus_goes_to_the_same_name(facts):
    assert _sent("origin +work", _facts(**facts)) == _same("work")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("+refs/heads/*:refs/heads/*", ["main", "spec/a", "work"]),
        ("+:", ["main", "work"]),
        ("+work", ["work"]),
        ("+refs/heads/work", ["work"]),
        ("+HEAD", ["HEAD"]),
        ("+@", ["@"]),
        ("+v1", []),
    ],
)
def test_a_plus_on_a_configured_refspec_is_no_part_of_a_name(value, expected):
    facts = _facts(remote_push={"origin": (value,)})
    refs = sent(read_push([]), facts)
    assert [ref.source.removeprefix("refs/heads/") for ref in refs] == expected
    assert all(ref.branch in facts.branches for ref in refs)
    assert [ref.destination for ref in refs] == [
        f"refs/heads/{ref.branch}" for ref in refs
    ]


@pytest.mark.parametrize(
    ("value", "judged_as"),
    [
        ("+work:spec/b", Judged("spec/b", "refs/heads/work")),
        ("+spec/a:main", Judged("spec/a", "refs/heads/spec/a")),
    ],
)
def test_a_configured_source_with_a_plus_names_its_branch(value, judged_as):
    facts = _facts(remote_push={"origin": (value,)})
    assert judged(sent(read_push([]), facts)) == (judged_as,)


@pytest.mark.parametrize(
    ("name", "destination"),
    [("typo", "refs/heads/typo"), ("refs/notes/commits", "refs/notes/commits")],
)
def test_a_name_that_is_neither_a_branch_nor_a_tag_is_kept(name, destination):
    assert _sent(f"origin {name}", _facts()) == [(name, "", destination)]


def test_matching_sends_each_local_branch_the_remote_has():
    assert _sent("origin :", _facts()) == _same("main", "work")
    assert _sent("origin +:", _facts()) == _same("main", "work")


def test_a_pattern_sends_each_branch_it_matches():
    line = "origin refs/heads/spec/*:refs/heads/copy/*"
    assert _sent(line, _facts()) == [
        ("refs/heads/spec/a", "spec/a", "refs/heads/copy/a")
    ]


@pytest.mark.parametrize(
    ("push_default", "destination"),
    [
        ("", "refs/heads/spec/a"),
        ("simple", "refs/heads/spec/a"),
        ("current", "refs/heads/spec/a"),
        ("upstream", "refs/heads/up"),
    ],
)
def test_push_default_decides_a_push_with_no_refspec(push_default, destination):
    facts = _facts(push_default=push_default, branch_merge={"spec/a": "refs/heads/up"})
    assert _sent("", facts) == [_to("spec/a", destination)]


def test_push_default_matching_and_nothing():
    assert _sent("", _facts(push_default="matching")) == _same("main", "work")
    assert _sent("", _facts(push_default="nothing")) == []


@pytest.mark.parametrize(
    "push_default", ["", "simple", "current", "upstream", "nothing"]
)
def test_on_a_detached_head_push_default_sends_nothing(push_default):
    assert _sent("", _facts(current="", push_default=push_default)) == []


def test_on_a_detached_head_matching_and_the_configured_refspecs_still_send():
    matching = _facts(current="", push_default="matching")
    assert _sent("", matching) == _same("main", "work")
    configured = _facts(current="", remote_push={"origin": ("work",)})
    assert _sent("", configured) == _same("work")


def test_the_configured_refspecs_decide_over_push_default():
    facts = _facts(
        push_default="nothing",
        remote_push={"origin": ("work:spec/b",)},
    )
    assert _sent("", facts) == [_to("work", "refs/heads/spec/b")]


@pytest.mark.parametrize(
    ("line", "facts", "remote"),
    [
        ("named", {"remote_push_default": "other"}, "named"),
        (
            "",
            {"branch_push_remote": {"spec/a": "p"}, "remote_push_default": "d"},
            "p",
        ),
        ("", {"remote_push_default": "d", "branch_remote": {"spec/a": "r"}}, "d"),
        ("", {"branch_remote": {"spec/a": "r"}, "only_remote": "o"}, "r"),
        ("", {"only_remote": "o"}, "o"),
        ("", {}, "origin"),
    ],
)
def test_the_remote_is_the_one_git_chooses(line, facts, remote):
    push = {remote: (f"work:{remote}-got-it",)}
    refs = sent(read_push(line.split()), _facts(remote_push=push, **facts))
    assert [ref.destination for ref in refs] == [f"refs/heads/{remote}-got-it"]


@pytest.mark.parametrize(
    ("local_ref", "current", "branch"),
    [
        ("refs/heads/spec/a", "work", "spec/a"),
        ("HEAD", "work", "work"),
        ("@", "work", "work"),
        ("HEAD", "", ""),
        ("refs/tags/v1", "work", ""),
        ("1" * 40, "work", ""),
    ],
)
def test_the_local_branch_of_what_git_names(local_ref, current, branch):
    assert named_by_git(local_ref, "c0", "refs/heads/x", current) == PushedRef(
        "c0", branch, "refs/heads/x"
    )


@pytest.mark.parametrize(
    "line",
    [
        "",
        "origin spec/a",
        "origin heads/spec/a",
        "origin refs/heads/spec/a",
        "origin spec/a:spec/b",
        "origin :",
        "--all",
        "--mirror",
    ],
)
def test_a_branch_is_sent_by_its_full_ref_when_a_tag_shares_its_name(line):
    facts = _facts(
        tags=frozenset({"spec/a"}),
        remote_branches={"origin": frozenset({"spec/a"})},
    )
    sources = [ref.source for ref in sent(read_push(line.split()), facts)]
    assert "refs/heads/spec/a" in sources
    assert "spec/a" not in sources


def test_a_push_to_the_upstream_names_the_branch_by_its_full_ref():
    facts = _facts(
        tags=frozenset({"spec/a"}),
        push_default="upstream",
        branch_merge={"spec/a": "refs/heads/up"},
    )
    assert _sent("", facts) == [_to("spec/a", "refs/heads/up")]


@pytest.mark.parametrize(
    "line", ["origin v1", "origin tags/v1", "origin refs/tags/v1", "origin v1:v1"]
)
def test_what_a_push_of_a_tag_sends_is_not_judged_as_before(line):
    assert judged(sent(read_push(line.split()), _facts())) == ()


def test_a_push_with_no_words_is_judged_as_the_checked_out_branch():
    assert judged_push(None, _facts()) == (Judged("spec/a", "HEAD"),)
    assert judged_push(None, _facts(current="")) == (Judged("", "HEAD"),)


def test_a_push_with_words_is_judged_on_what_it_sends():
    words = ("origin", "work")
    assert judged_push(words, _facts()) == (Judged("work", "refs/heads/work"),)


@pytest.mark.parametrize(
    "words",
    [
        ("origin", "HEAD:$B"),
        ("origin", "HEAD:${B}"),
        ("origin", "HEAD:$(git branch --show-current)"),
        ("origin", "HEAD:`git", "branch", "--show-current`"),
        ("origin", "work", "$B"),
        ("$REMOTE", "work"),
        ("-o", "$NOTE", "origin", "work"),
        ("--delete", "origin", "$B"),
    ],
)
def test_a_push_with_an_expansion_is_judged_as_the_checked_out_branch_too(words):
    assert Judged("spec/a", "HEAD") in judged_push(words, _facts())


@pytest.mark.parametrize(
    "line",
    [
        "--delete --no-delete",
        "-d --no-delete",
        "--delete --no-del",
        "--tags --no-tags",
        "--tags --no-ta",
        "--all --no-all",
        "--all --no-branches",
        "--branches --no-all",
        "--mirror --no-mirror",
    ],
)
def test_a_flag_taken_back_leaves_the_checked_out_branch_judged(line):
    assert judged_push(line.split(), _facts()) == (
        Judged("spec/a", "refs/heads/spec/a"),
    )


def test_a_push_that_xargs_adds_words_to_judges_the_checked_out_branch_too():
    (push,) = push_folders("echo spec/a | xargs git push origin v1")
    words, fed = push.words, push.fed
    facts = _facts(tags=frozenset({"v1"}))
    assert judged_push(words, facts) == ()
    assert judged_push(words, facts, fed) == (Judged(facts.current, "HEAD"),)


@pytest.mark.parametrize(
    "line", ["", "origin", "origin HEAD", "origin @", "origin +HEAD:spec/a"]
)
@pytest.mark.parametrize("other", ["/repo", None])
def test_a_push_that_a_switch_can_change_is_refused(line, other):
    switches = [("git switch x", other)]

    cause = unsaid(line.split(), "", "/repo", switches)

    assert cause == Cause("git switch x", True)


def test_a_push_from_an_unknown_repository_is_refused_after_any_switch():
    cause = unsaid((), "", None, [("git switch x", "/other")])

    assert cause == Cause("git switch x", True)


def test_a_push_with_a_word_the_shell_expands_is_refused():
    assert unsaid(("origin", "$B"), "$B", None, []) == Cause("$B", False)


@pytest.mark.parametrize(
    ("line", "switches"),
    [
        ("origin spec/a", [("git switch x", "/repo")]),
        ("--all", [("git switch x", "/repo")]),
        ("--branches", [("git switch x", "/repo")]),
        ("--mirror", [("git switch x", "/repo")]),
        ("--tags", [("git switch x", "/repo")]),
        ("", [("git switch x", "/other")]),
        ("", []),
    ],
)
def test_a_push_that_says_what_it_sends_is_left_to_be_judged(line, switches):
    assert unsaid(line.split(), "", "/repo", switches) is None


def test_what_was_read_for_a_push_cannot_be_changed_afterwards():
    merges = {"work": "refs/heads/up"}
    facts = PushFacts("work", branch_merge=merges)
    merges["work"] = "refs/heads/other"

    assert facts.branch_merge == {"work": "refs/heads/up"}
    assert hash(facts) == hash(
        PushFacts("work", branch_merge={"work": "refs/heads/up"})
    )


SPEC_DIFF = Diffed("spec/a", "spec/a", ("api/x.py",), None)
NO_DIFF = Diffed("plan/a", "plan/a", (), "bad revision")
SWITCHED = Cause("switch", True)
INTENT = frozenset({"intent/a/intent.md"})


def never_read():
    raise AssertionError("a line refused for its folder is not judged")
    yield


def test_a_lost_folder_refuses_the_whole_line_and_nothing_else_is_read():
    lost = [Lost("$A", None), Lost("$B", SWITCHED), Lost("$C", SWITCHED)]

    found = refusals(lost, never_read())

    assert found == Refusals(folder="$A", causes=(SWITCHED,))
    assert found


def test_a_folder_written_as_nothing_still_refuses():
    assert refusals([Lost("", None)], never_read())


def test_a_push_with_a_cause_is_refused_for_it_and_not_judged():
    push = Pushed("main", INTENT, SWITCHED, (SPEC_DIFF, NO_DIFF))

    assert refusals([], [push]) == Refusals(causes=(SWITCHED,))


def test_two_readings_of_a_push_give_one_refusal_of_each_kind():
    push = Pushed("main", INTENT, diffs=(SPEC_DIFF, NO_DIFF))

    found = refusals([], [push, push])

    assert [name for name, _ in found.denied] == ["spec/a"]
    assert found.unread == (("plan/a", undiffed("plan/a", "main", "bad revision")),)
    assert (found.folder, found.causes) == (None, ())


def test_a_line_with_nothing_wrong_is_not_refused():
    push = Pushed("main", INTENT, diffs=(Diffed("x", "x", ("api/x.py",), None),))

    assert not refusals([], [push])


@pytest.mark.parametrize(
    ("changed", "said", "words"),
    [
        ((), "boom", "could not work out what 'spec/a' changes against main: boom"),
        ((), None, "'spec/a' changes no file, so there is nothing to stop"),
        (("api/x.py",), None, "the guard denies what 'spec/a' changes"),
    ],
)
def test_a_branch_task_stop_may_not_push_is_refused(changed, said, words):
    assert words in stopping("spec/a", "main", changed, said, INTENT).refused


def test_a_branch_task_stop_may_push_gives_the_marked_files():
    on_main = frozenset({"intent/a/plan.md", "intent/a/tasks/t/task.md"})
    changed = ("api/x.py", "intent/a/plan.md")

    found = stopping("task/a/t", "main", changed, None, on_main)

    assert found == Stopping(marks=("intent/a/plan.md",))
