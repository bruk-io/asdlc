import json
from dataclasses import replace

from asdlc.domain.documents import Finding
from asdlc.domain.guard import Ruling, Verdict
from asdlc.domain.rebuild import Difference, Judged, Score, Told
from asdlc.domain.rebuild import Verdict as Found
from asdlc.domain.requirements import Progress, Requirement, Standing
from asdlc.domain.tasks import Intent, Pull, Stage, State, Task
from asdlc.presentation import data, hook, output, text


def requirement(id: str, title: str, **changes: object) -> Requirement:
    fields = dict(
        id=id,
        title=title,
        replaces=None,
        replaced_by=None,
        retired_by=None,
        steps=(),
        tasks=(),
        standing=Standing.IN_FORCE,
        progress=Progress.APPROVED,
    )
    return Requirement(**(fields | changes))


OLD = requirement(
    "old.R3",
    "Refresh every 60 seconds",
    replaced_by="new.R1",
    standing=Standing.REPLACED,
    steps=("old / Step 2",),
    tasks=("old/02-panel",),
)
NEW = requirement(
    "new.R1", "Update within 2 seconds", replaces="old.R3", progress=Progress.IN_TASKS
)


def test_a_finding_is_path_rule_message():
    found = Finding("intent/a/spec.md", "kind", "must say 'kind: spec'")
    assert text.finding_line(found) == "intent/a/spec.md\tkind\tmust say 'kind: spec'"
    assert data.finding(found) == {
        "path": "intent/a/spec.md",
        "rule": "kind",
        "message": "must say 'kind: spec'",
    }


def test_a_requirement_is_id_state_title():
    assert text.requirement_line(NEW) == "new.R1\tin tasks\tUpdate within 2 seconds"
    assert text.requirement_line(OLD) == "old.R3\treplaced\tRefresh every 60 seconds"


def test_the_state_of_a_retired_requirement():
    gone = requirement(
        "old.R1", "Fax a copy", retired_by="paperless", standing=Standing.RETIRED
    )
    assert text.state(gone) == "retired"
    assert data.requirement(gone)["retired_by"] == "paperless"


def test_a_marked_requirement_that_is_replaced_prints_not_accepted():
    marked = replace(
        requirement("old.R3", "Fax a copy"),
        replaced_by="new.R1",
        standing=Standing.REPLACED,
        progress=Progress.NOT_ACCEPTED,
    )
    assert text.requirement_line(marked) == "old.R3\tnot accepted\tFax a copy"


def test_a_requirement_in_full_is_a_field_per_line_then_its_lineage():
    assert text.requirement_record(OLD, (OLD, NEW)).split("\n") == [
        "id\told.R3",
        "title\tRefresh every 60 seconds",
        "state\treplaced",
        "replaces\t",
        "replaced-by\tnew.R1",
        "retired-by\t",
        "step\told / Step 2",
        "task\told/02-panel",
        "lineage\told.R3",
        "lineage\tnew.R1",
    ]


def test_a_requirement_as_json_keeps_every_field_and_its_lineage():
    document = data.requirement_in_full(NEW, (OLD, NEW))
    assert document == {
        "id": "new.R1",
        "title": "Update within 2 seconds",
        "state": "in tasks",
        "standing": "in force",
        "progress": "in tasks",
        "replaces": "old.R3",
        "replaced_by": None,
        "retired_by": None,
        "steps": [],
        "tasks": [],
        "lineage": ["old.R3", "new.R1"],
    }
    json.dumps(document)


def test_a_ruling_is_verdict_path_reason():
    found = Ruling("intent/a/spec.md", Verdict.DENY, "another document")
    assert text.ruling_line(found) == "deny\tintent/a/spec.md\tanother document"
    assert data.ruling(found)["verdict"] == "deny"


def listing(records, **flags):
    return output.listing(
        records,
        line=text.requirement_line,
        identifier=lambda r: r.id,
        document=data.requirement,
        as_json=flags.get("as_json", False),
        quiet=flags.get("quiet", False),
    )


def test_a_listing_is_lines_or_identifiers_or_one_json_array():
    assert listing([OLD, NEW]).count("\n") == 1
    assert listing([OLD, NEW], quiet=True) == "old.R3\nnew.R1"
    assert [r["id"] for r in json.loads(listing([OLD, NEW], as_json=True))] == [
        "old.R3",
        "new.R1",
    ]
    assert json.loads(listing([OLD, NEW], as_json=True, quiet=True)) == [
        "old.R3",
        "new.R1",
    ]


def test_an_empty_listing_prints_nothing_and_is_an_empty_array_as_json():
    assert listing([]) == ""
    assert listing([], as_json=True) == "[]"


def test_a_single_record_is_in_full_or_its_identifier_or_one_json_object():
    def single(**flags):
        return output.single(
            text="in full",
            identifier="new.R1",
            document={"id": "new.R1"},
            as_json=flags.get("as_json", False),
            quiet=flags.get("quiet", False),
        )

    assert single() == "in full"
    assert single(quiet=True) == "new.R1"
    assert json.loads(single(as_json=True)) == {"id": "new.R1"}
    assert json.loads(single(as_json=True, quiet=True)) == "new.R1"


def test_an_error_leads_with_the_word():
    assert text.error("no branch 'x'") == "Error: no branch 'x'"


def test_a_push_denial_names_the_branch_and_each_file():
    denied = (Ruling("app.py", Verdict.DENY, "this branch adds a spec"),)
    said = hook.push_denial((("spec/claims", denied),), ())
    output = json.loads(said)["hookSpecificOutput"]
    assert output["hookEventName"] == "PreToolUse"
    assert output["permissionDecision"] == "deny"
    assert "'spec/claims'" in output["permissionDecisionReason"]
    assert "- app.py: this branch adds a spec" in output["permissionDecisionReason"]


def test_lint_feedback_is_the_json_claude_code_reads_after_an_edit():
    found = (Finding("intent/a/spec.md", "kind", "must say 'kind: spec'"),)
    output = json.loads(hook.lint_feedback(found))["hookSpecificOutput"]
    assert output["hookEventName"] == "PostToolUse"
    assert (
        "- intent/a/spec.md: [kind] must say 'kind: spec'"
        in output["additionalContext"]
    )


def test_a_clean_document_gives_claude_nothing_to_read():
    assert hook.lint_feedback(()) == ""


def test_the_git_hook_runs_the_guard_and_is_recognised_as_ours():
    script = hook.git_hook("pre-push")
    assert script.startswith("#!/bin/sh\n")
    assert "uv tool install" in script
    assert hook.ours(script)
    assert not hook.ours("#!/bin/sh\nnpm test\n")


def test_the_git_hook_ends_by_handing_over_to_the_pre_push_hook():
    script = hook.git_hook("pre-push")
    assert script.endswith("\nfi\nexec asdlc hook run pre-push\n")
    assert "asdlc branch check" not in script


def test_a_denied_push_names_the_branch_and_each_file_with_its_reason():
    denied = [
        Ruling("app.py", Verdict.DENY, "only the spec"),
        Ruling("lib.py", Verdict.DENY, "nor this"),
    ]
    assert text.push_denied("spec/claims", denied).splitlines() == [
        "asdlc guard: the branch 'spec/claims' changes files it may not, so nothing "
        "was pushed.",
        "- app.py: only the spec",
        "- lib.py: nor this",
    ]


def test_an_unread_push_names_what_was_sent_and_says_what_to_do():
    said = text.push_unread("spec/claims", "abc123", "fatal: no merge base")
    assert "what 'abc123', sent to be judged as 'spec/claims'" in said
    assert "since main could not be read" in said
    assert "Make the branch or fetch the history first" in said
    assert "push as a command of its own" in said
    assert said.endswith("git said: fatal: no merge base")


def test_an_unread_push_says_so_when_git_printed_nothing():
    assert text.push_unread("a", "a", "").endswith("git said: nothing")


TASK = Task(
    id="claims/02-panel",
    slug="claims",
    name="02-panel",
    title="the status panel",
    step="2",
    size="5",
    delivers=("R1", "R3"),
    depends=("claims/01-endpoint",),
    branch="task/claims/02-panel",
    has_plan=True,
    state=State.WAITING,
)
INTENT = Intent("claims", "claims status", "J. Ortiz", "", Stage.TASKS, (TASK,))


def test_a_task_is_id_state_size_step_title():
    assert text.task_line(TASK) == "claims/02-panel\twaiting\t5\t2\tthe status panel"
    assert data.task(TASK)["depends"] == ["claims/01-endpoint"]
    json.dumps(data.task(TASK))


def test_a_task_in_full():
    assert text.task_record(TASK).split("\n") == [
        "id\tclaims/02-panel",
        "title\tthe status panel",
        "state\twaiting",
        "step\t2",
        "size\t5",
        "branch\ttask/claims/02-panel",
        "pull-request\t",
        "own-plan\tyes",
        "delivers\tR1",
        "delivers\tR3",
        "depends\tclaims/01-endpoint",
    ]


def test_a_task_gives_its_pull_request_and_is_empty_with_none():
    link = "https://example.invalid/pull/7"
    opened = replace(TASK, state=State.CLAIMED, pull_request=link)
    assert f"pull-request\t{link}" in text.task_record(opened).split("\n")
    assert data.task(opened)["pull_request"] == link
    assert data.task(TASK)["pull_request"] is None
    assert text.task_line(opened).split("\t")[:2] == ["claims/02-panel", "claimed"]
    assert link not in text.task_line(opened)


def test_an_intent_is_slug_stage_parent_title():
    assert text.intent_line(INTENT) == "claims\ttasks\t\tclaims status"
    assert (
        text.intent_record(INTENT).split("\n")[-1] == "task\tclaims/02-panel\twaiting"
    )
    assert data.intent(INTENT) == {
        "slug": "claims",
        "title": "claims status",
        "author": "J. Ortiz",
        "parent": None,
        "stage": "tasks",
        "tasks": [{"id": "claims/02-panel", "state": "waiting"}],
    }


def test_an_open_pull_request_of_a_closing_intent_is_its_branch_and_link():
    pull = Pull("spec/claims", 7, "https://example.invalid/pull/7", False)
    assert text.open_pull_line(pull) == (
        "Open pull request on spec/claims: https://example.invalid/pull/7"
    )


def test_pull_requests_that_cannot_be_listed_are_said_to_be():
    said = text.unlisted_pulls("claims")
    assert said.startswith("Warning: the open pull requests could not be listed")
    assert "'claims'" in said


def test_a_document_that_cannot_be_read_is_a_warning_with_its_path_and_ref():
    finding = Finding("intent/a/spec.md", "unreadable", "cannot be read: why")
    assert text.unreadable_line(finding) == (
        "Warning: intent/a/spec.md cannot be read: why"
    )
    assert text.unreadable_line(finding, "origin/main") == (
        "Warning: intent/a/spec.md at origin/main cannot be read: why"
    )


def test_a_refusal_for_what_cannot_be_read_names_each_path():
    paths = ("intent/a/plan.md", "intent/a/spec.md")
    assert text.unreadable_refusal("close intent 'a'", paths) == (
        "cannot close intent 'a' while these cannot be read: "
        "intent/a/plan.md, intent/a/spec.md"
    )


DIFFERS = Difference("step 3", 8, "Total 1.00", "Total\t2.00")


def test_a_difference_is_its_place_and_both_lines_on_one():
    assert text.difference_line(DIFFERS) == "step 3\t8\tTotal 1.00\tTotal\\t2.00"
    gone = Difference("file a", 0, "it is there", None)
    assert text.difference_line(gone) == "file a\t0\tit is there\t(none)"
    assert data.difference(gone) == {
        "place": "file a",
        "line": 0,
        "old": "it is there",
        "new": None,
    }


def test_a_line_a_side_left_keeps_its_blanks_and_shows_its_control_characters():
    assert text.told_line(Told("file a", 2, "  a\x00")) == "file a\t2\t  a\\x00"


def test_a_judged_case_says_why_and_where_it_first_differs():
    same = Judged("a", "pay", Found.SAME)
    assert text.judged_line(same) == "a\tsame\t"
    differs = Judged("a", "pay", Found.DIFFERENT, (DIFFERS, DIFFERS), "the rebuild: x")
    assert text.judged_line(differs) == (
        "a\tdifferent\tthe rebuild: x; step 3, line 8: "
        "old 'Total 1.00', new 'Total\\t2.00', and 1 more"
    )
    assert data.judged(differs)["differences"] == [data.difference(DIFFERS)] * 2


def test_a_score_names_each_verdict_and_an_intent_that_is_missing():
    assert text.score_line(Score("pay", (4, 1, 2, 3))) == (
        "pay\tsame 4\tdecided 1\tdifferent 2\tbroken 3"
    )
    assert text.score_line(Score("", (1, 0, 0, 0))).startswith("-\t")
    assert data.score(Score("pay", (4, 1, 2, 3))) == {
        "intent": "pay",
        "same": 4,
        "decided": 1,
        "different": 2,
        "broken": 3,
    }


def test_what_could_not_be_judged_is_counted_apart_from_what_passed():
    verdicts = [Found.SAME, Found.DECIDED, Found.DIFFERENT]
    assert text.score_of(verdicts) == "passed 2 of 3"
    assert text.score_of([*verdicts, Found.BROKEN]) == (
        "passed 2 of 4, and 1 could not be judged"
    )
