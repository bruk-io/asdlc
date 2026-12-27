from dataclasses import replace

from asdlc.domain.tasks import State, Task
from asdlc.presentation import pull

TASK = Task(
    id="claims/02-panel",
    slug="claims",
    name="02-panel",
    title="the status panel",
    step="2",
    size="5",
    delivers=("R1", "R3", "notices.R2"),
    depends=("claims/01-endpoint",),
    branch="task/claims/02-panel",
    has_plan=False,
    state=State.READY,
)


def test_a_tasks_pull_request_is_titled_for_the_task():
    assert pull.title(TASK) == "Task: the status panel"


def test_the_description_names_the_tasks_document_and_each_requirement_in_full():
    assert pull.description(TASK) == (
        "Builds `intent/claims/tasks/02-panel/task.md`.\n"
        "\n"
        "Delivers:\n"
        "\n"
        "- claims.R1\n"
        "- claims.R3\n"
        "- notices.R2\n"
        "\n"
        "`asdlc task start` opened this as a draft before any work was done.\n"
    )


def test_a_task_that_delivers_nothing_has_no_list():
    described = pull.description(replace(TASK, delivers=()))
    assert "Delivers" not in described
    assert described.startswith("Builds `intent/claims/tasks/02-panel/task.md`.\n\n`")


def test_the_comment_gives_the_commit_and_each_check_with_its_status_and_output():
    body = pull.comment("abc123", [("just check", 0, "ok\n"), ("false", 1, "")], ())

    assert body == (
        "`asdlc task stop` ran the checks on abc123.\n\n"
        "```\njust check\n```\n\nExit status 0.\n\n```\nok\n```\n\n"
        "```\nfalse\n```\n\nExit status 1.\n\n```\n```\n"
    )


def test_output_holding_a_fence_cannot_end_its_block():
    body = pull.comment("abc", [("cat notes", 0, "```\ninside\n````")], ())

    assert "`````\n```\ninside\n````\n`````" in body


def test_the_comment_names_the_files_the_checks_left():
    body = pull.comment("abc", [("x", 0, "")], ("api/a.py", "new.txt"))

    assert body.endswith("changed or untracked:\n\n```\napi/a.py\nnew.txt\n```\n")


def test_the_comment_gives_each_marked_file_its_messages_and_then_the_message():
    body = pull.comment(
        "abc", [("x", 0, "")], (), [("intent/a/plan.md", ["why"])], "could not finish"
    )

    assert body.endswith(
        "This branch changes `intent/a/plan.md`, which is accepted work:\n\n"
        "```\nwhy\n```\n\ncould not finish\n"
    )
