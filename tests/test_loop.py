"""The saved loop workflow, run with stand-ins for its agents. No model runs here."""

import json
import re
import shutil
import subprocess

import pytest

from tests.conftest import ROOT

LOOP = (ROOT / ".claude" / "workflows" / "asdlc-loop.js").read_text()

pytestmark = pytest.mark.skipif(
    not (shutil.which("node") and shutil.which("jq")), reason="needs node and jq"
)


def program(name: str) -> str:
    """Give the jq program the loop hands an agent, as the agent reads it."""
    (found,) = re.findall(rf"where {name} is this, in single quotes: (.*)", LOOP)
    found = found.split("\\n")[0] if name == "COMMENTS" else found
    return found.replace("\\\\", "\\")


def jq(name: str, data: object) -> list[object]:
    run = subprocess.run(
        ["jq", "-c", program(name)],
        input=json.dumps(data),
        capture_output=True,
        text=True,
        check=True,
    )
    return [json.loads(line) for line in run.stdout.splitlines()]


def comment(body: str, at: str, association: str = "NONE", mine: bool = False):
    return {
        "body": body,
        "createdAt": at,
        "authorAssociation": association,
        "viewerDidAuthor": mine,
    }


OK = "asdlc-loop review: no problems found"
BAD = "asdlc-loop review: problems found"


def verdict(*comments: object) -> object:
    pull = {
        "commits": [{"committedDate": "2026-01-02T00:00:00Z"}],
        "files": [{"path": "a.py"}],
        "comments": list(comments),
    }
    (read,) = jq("REVIEW", pull)
    return read["review"]


@pytest.mark.parametrize("association", ["NONE", "CONTRIBUTOR", "MEMBER", "OWNER"])
def test_a_verdict_from_anyone_else_is_not_read(association: str):
    assert verdict(comment(OK, "2026-01-03T00:00:00Z", association)) == ""


def test_the_newest_verdict_of_this_account_counts():
    mine = comment(BAD + "\r\nmore", "2026-01-03T00:00:00Z", mine=True)
    theirs = comment(OK, "2026-01-04T00:00:00Z")
    later = comment(OK, "2026-01-05T00:00:00Z", "MEMBER", mine=True)

    assert verdict(mine, theirs) == "problems found"
    assert verdict(mine, theirs, later) == "no problems found"


def test_a_verdict_older_than_the_last_commit_is_not_read():
    assert verdict(comment(OK, "2026-01-01T00:00:00Z", mine=True)) == ""


def test_a_resumed_builder_reads_every_kind_of_writing_of_this_account_alone():
    def nodes(kind: str) -> dict[str, object]:
        theirs = {"viewerDidAuthor": False, "body": f"their {kind}"}
        mine = {"viewerDidAuthor": True, "body": f"my {kind}"}
        return {"nodes": [theirs, mine]}

    inline = {"viewerDidAuthor": True, "path": "a.py", "body": "here"}
    empty = {"viewerDidAuthor": True, "body": ""}
    pull = {
        "comments": nodes("comment"),
        "reviews": {"nodes": [*nodes("review")["nodes"], empty]},
        "reviewThreads": {"nodes": [{"comments": {"nodes": [inline]}}]},
    }
    read = jq("COMMENTS", {"data": {"resource": pull}})

    assert read == ["my comment", "my review", "a.py: here"]


def row(number: int, branch: str, state: str):
    return {
        "number": number,
        "headRefName": branch,
        "url": f"u/{number}",
        "state": state,
        "isDraft": False,
    }


def test_the_pull_requests_kept_are_those_that_can_hold_a_step():
    rows = [
        row(1, "spec/a", "CLOSED"),
        row(2, "spec/a", "MERGED"),
        row(3, "plan/a", "MERGED"),
        row(4, "plan/a", "CLOSED"),
        row(5, "change/b", "MERGED"),
        row(6, "tasks/a", "OPEN"),
        row(7, "fix/x", "CLOSED"),
    ]
    (kept,) = jq("PULLS", rows)

    assert sorted(p["url"] for p in kept) == ["u/4", "u/5", "u/6"]


# Runs the loop with each agent answered from `answers` by its label.
HARNESS = """
const answers = JSON.parse(process.argv[1])
const asked = []
const agent = async (prompt, options) => {
  asked.push(options.label)
  if (options.label === 'run folder') return { runDir: '/tmp/asdlc-loop-run.abc123' }
  if (options.label === 'state') return answers.state
  if (options.label === 'cleanup') return { removed: [], remaining: [], kept: [] }
  return null
}
const pipeline = async (items, ...stages) => {
  for (const item of items) {
    let value = item
    for (const stage of stages) value = await stage(value, item)
  }
}
const run = new (Object.getPrototypeOf(async () => {}).constructor)(
  'args', 'agent', 'pipeline', 'phase', 'log', answers.script)
run({ root: '/r', repo: 'a/b' }, agent, pipeline, () => {}, () => {})
  .then((result) => console.log(JSON.stringify({ asked, result })))
"""


def labels(close: str) -> list[str]:
    """Give the agents the loop starts when close/a's pull request is `close`."""
    state = {
        "error": "",
        "costlyChecks": [],
        "intents": [{"slug": "a", "stage": "intent", "title": "A"}],
        "tasks": [
            {"id": "a/01-x", "state": "ready", "size": "1", "title": "X"},
        ],
        "uncut": [],
        "pulls": [
            {
                "branch": "close/a",
                "url": "u/1",
                "state": close,
                "draft": False,
                "review": "",
                "files": [],
            }
        ],
        "unmergedBranches": [],
        "defects": [],
    }
    script = LOOP.replace("export const meta", "const meta", 1)
    run = subprocess.run(
        ["node", "-e", HARNESS, json.dumps({"state": state, "script": script})],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(run.stdout)["asked"]


def test_an_open_close_pull_request_holds_the_intent_and_its_tasks():
    assert labels("OPEN") == ["run folder", "state", "cleanup"]


def test_a_close_that_was_turned_down_holds_nothing():
    assert labels("CLOSED") == [
        "run folder",
        "state",
        "build:a/01-x",
        "spec:a",
        "cleanup",
    ]
