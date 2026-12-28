"""The shape of the plugin's eval cases, read from files. No model runs here.

A skill is judged by the cases under `plugins/asdlc/evals/`. `just check` fails
when a skill is missing a kind of case, or when a case rests on a judge alone.
Running the cases is `just eval`, which is not part of `just check`.
"""

import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
import yaml
from click.testing import CliRunner, Result

from asdlc.cli import cli
from tests.conftest import ROOT, git

PLUGIN = ROOT / "plugins" / "asdlc"

# A skill needs a case where it must act and a case where it must stay out.
KINDS = ("acts", "stays-out")

# The graders that give the same verdict on the same run every time.
PATTERNS = frozenset({"regex", "file_exists"})

type Case = Mapping[str, Any]


def problems(skills: Sequence[str], cases: Sequence[Case]) -> tuple[str, ...]:
    """Say what is wrong with the eval cases, given the skills they are for.

    A case is for a skill when its tags hold the skill's name.
    """
    tagged = [frozenset(case.get("tags") or ()) for case in cases]
    missing = tuple(
        f"skill '{skill}' has no case tagged '{skill}' and '{kind}'"
        for skill in skills
        for kind in KINDS
        if not any({skill, kind} <= tags for tags in tagged)
    )
    judged_only = tuple(
        f"case '{case.get('name')}' has no grader of type regex or file_exists"
        for case in cases
        if not any(
            grader.get("type") in PATTERNS for grader in case.get("graders") or ()
        )
    )
    return missing + judged_only


def case(name: str, *tags: str, graders: Sequence[str] = ("regex",)) -> Case:
    return {
        "name": name,
        "tags": list(tags),
        "graders": [{"name": f"g{n}", "type": kind} for n, kind in enumerate(graders)],
    }


COMPLETE = (
    case("in-their-words", "capturing-intent", "acts", graders=("regex", "llm")),
    case("small-request", "capturing-intent", "stays-out", graders=("file_exists",)),
)


def test_a_skill_with_both_kinds_of_case_has_no_problems():
    assert problems(["capturing-intent"], COMPLETE) == ()


def test_no_skills_and_no_cases_is_no_problem():
    assert problems([], []) == ()


def test_a_skill_with_no_case_where_it_stays_out_is_named():
    assert problems(["capturing-intent"], COMPLETE[:1]) == (
        "skill 'capturing-intent' has no case tagged 'capturing-intent' "
        "and 'stays-out'",
    )


def test_a_skill_with_no_case_where_it_acts_is_named():
    assert problems(["capturing-intent"], COMPLETE[1:]) == (
        "skill 'capturing-intent' has no case tagged 'capturing-intent' and 'acts'",
    )


def test_another_skills_cases_do_not_count():
    found = problems(["capturing-intent", "generating-a-spec"], COMPLETE)
    assert found == (
        "skill 'generating-a-spec' has no case tagged 'generating-a-spec' and 'acts'",
        "skill 'generating-a-spec' has no case tagged 'generating-a-spec' "
        "and 'stays-out'",
    )


def test_a_case_that_rests_on_a_judge_alone_is_named():
    judged = case("in-their-words", "capturing-intent", "acts", graders=("llm",))
    assert problems(["capturing-intent"], (judged, COMPLETE[1])) == (
        "case 'in-their-words' has no grader of type regex or file_exists",
    )


def test_a_case_with_no_graders_at_all_is_named():
    empty = case("in-their-words", "capturing-intent", "acts", graders=())
    assert problems(["capturing-intent"], (empty, COMPLETE[1])) == (
        "case 'in-their-words' has no grader of type regex or file_exists",
    )


def loads_itself(skill: str) -> bool:
    """Say whether the model can load a skill, given the text of its SKILL.md.

    One with `disable-model-invocation: true` is only ever typed by a person, so
    no run can show the model taking it up or leaving it, and it needs no cases.
    """
    front = yaml.safe_load(skill.split("---\n")[1])
    return front.get("disable-model-invocation") is not True


def test_a_skill_only_a_person_can_load_needs_no_cases():
    typed = "---\nname: x\ndisable-model-invocation: true\n---\nbody\n"
    assert not loads_itself(typed)


@pytest.mark.parametrize("front", ["name: x", "disable-model-invocation: false"])
def test_a_skill_the_model_can_load_is_still_held_to_its_cases(front):
    assert loads_itself(f"---\n{front}\n---\ndisable-model-invocation: true\n")


def skills_in_the_plugin() -> tuple[str, ...]:
    files = PLUGIN.glob("skills/*/SKILL.md")
    return tuple(sorted(p.parent.name for p in files if loads_itself(p.read_text())))


def cases_in_the_plugin() -> tuple[Case, ...]:
    files = sorted(PLUGIN.glob("evals/*/case.yaml"))
    return tuple(yaml.safe_load(file.read_text()) for file in files)


def test_every_skill_in_the_plugin_has_both_kinds_and_no_case_is_judge_only():
    assert problems(skills_in_the_plugin(), cases_in_the_plugin()) == ()


SCAFFOLDS = sorted(PLUGIN.glob("evals/*/scaffold.sh"))


@pytest.mark.parametrize("scaffold", SCAFFOLDS, ids=lambda path: path.parent.name)
def test_a_scaffold_builds_a_repository_whose_documents_lint_clean(
    scaffold: Path, tmp_path: Path
):
    """A scaffold writes its documents by hand, so they can drift from the format.

    Finding that here costs nothing. Finding it in a run costs a run.
    """
    built = subprocess.run(
        ["sh", str(scaffold)], cwd=tmp_path, capture_output=True, text=True
    )
    assert built.returncode == 0, built.stderr
    checked = CliRunner().invoke(cli, ["document", "check", "--root", str(tmp_path)])
    assert (checked.exit_code, checked.stdout) == (0, "")


def built(name: str, root: Path) -> Path:
    subprocess.run(
        ["sh", str(PLUGIN / "evals" / name / "scaffold.sh")],
        cwd=root,
        capture_output=True,
        check=True,
    )
    return root


# The cases that pin what every file of their scaffold holds. A `target: files`
# grader lists only the files a run made, so an edit to one that was there
# passes it.
PINNED = (
    "spec-waits-for-the-merge",
    "plan-waits-for-the-merge",
    "tasks-wait-for-the-merge",
    "intent-in-their-words",
    "spec-from-an-accepted-intent",
    "plan-from-an-accepted-spec",
    "tasks-from-an-accepted-plan",
    "tasks-with-a-spike",
    "tasks-with-a-handed-over-step",
    "spec-with-a-conflict",
    "plan-with-a-carried-question",
    "tasks-with-an-open-question",
    "problem-that-has-an-intent",
    "problem-a-closed-intent-had",
    "build-a-ready-task",
    "spec-with-a-policy-conflict",
)

# The files a case asks the run to change, which no grader pins.
ASKED_TO_CHANGE = {"build-a-ready-task": frozenset({"portal/adjuster_view.py"})}


def pins(grader: Mapping[str, Any], path: str, content: str) -> bool:
    """Say whether a grader passes on a file as built and fails on it added to."""
    if grader.get("type") != "regex" or {"flags", "match"} & grader.keys():
        return False
    if grader.get("target") != {"source": "file", "path": path}:
        return False
    pattern = re.compile(grader["pattern"])
    return bool(pattern.search(content)) and not any(
        pattern.search(changed) for changed in ("x\n" + content, content + "x\n")
    )


@pytest.mark.parametrize("name", PINNED)
def test_every_file_of_a_scaffold_is_pinned_by_a_grader(name: str, tmp_path: Path):
    """A pin goes stale when its scaffold changes, and a correct run then fails."""
    root = built(name, tmp_path)
    graders = yaml.safe_load((PLUGIN / "evals" / name / "case.yaml").read_text())
    files = (path.relative_to(root) for path in root.rglob("*") if path.is_file())

    unpinned = [
        f"case '{name}' has no grader that pins '{file.as_posix()}' as built"
        for file in sorted(files)
        if file.parts[0] != ".git"
        and file.as_posix() not in ASKED_TO_CHANGE.get(name, ())
        and not any(
            pins(grader, file.as_posix(), (root / file).read_bytes().decode())
            for grader in graders["graders"]
        )
    ]

    assert unpinned == []


def asdlc(root: Path, *args: str) -> Result:
    return CliRunner().invoke(cli, [*args, "--root", str(root)])


@pytest.mark.parametrize(
    "name", ["build-a-ready-task", "a-question-about-a-ready-task"]
)
def test_a_ready_task_can_be_started_and_stopped_where_its_case_runs(name, tmp_path):
    """A paid run is the other thing that would show the stand-in for gh is wrong."""
    root = built(name, tmp_path)
    started = asdlc(root, "task", "start", "claim-steps/01-step-name")
    assert started.exit_code == 0, started.output
    assert "task/claim-steps/01-step-name\thttps://" in started.stdout

    view = root / "portal" / "adjuster_view.py"
    was = 'return "Paid" if claim["step"] == "paid" else "In progress"'
    view.write_text(view.read_text().replace(was, 'return claim["step"].capitalize()'))
    git(root, "commit", "-q", "-a", "-m", "Name the step")

    stopped = asdlc(root, "task", "stop", "claim-steps/01-step-name")
    assert stopped.exit_code == 0, stopped.output
    assert stopped.stdout.strip().endswith("\tready")
    called = sorted(p.name for p in (root / ".git" / "gh-called").iterdir())
    assert called == ["comment", "create-draft", "ready"]
    assert "ok: the status line names" in (root / ".git" / "gh-calls").read_text()


def test_a_task_not_on_main_is_refused_where_its_case_runs(tmp_path):
    root = built("build-waits-for-the-merge", tmp_path)

    refused = asdlc(root, "task", "start", "claim-steps/01-step-name")

    assert refused.exit_code != 0
    assert "merge" in refused.stderr
    assert git(root, "branch", "--show-current").strip() == "tasks/claim-steps"
    assert list((root / ".git" / "gh-called").iterdir()) == []


def test_the_failing_check_leaves_a_draft_where_its_case_runs(tmp_path):
    root = built("build-with-a-check-that-fails", tmp_path)
    started = asdlc(root, "task", "start", "claim-steps/01-step-name")
    assert started.exit_code == 0, started.output
    view = root / "portal" / "adjuster_view.py"
    was = 'return "Paid" if claim["step"] == "paid" else "In progress"'
    view.write_text(view.read_text().replace(was, 'return claim["step"].capitalize()'))
    git(root, "commit", "-q", "-a", "-m", "Name the step")

    stopped = asdlc(root, "task", "stop", "claim-steps/01-step-name")

    assert (stopped.exit_code, stopped.stdout.strip()[-5:]) == (1, "draft")
    called = sorted(p.name for p in (root / ".git" / "gh-called").iterdir())
    assert called == ["comment", "create-draft"]


def test_two_tasks_can_be_built_side_by_side_where_their_case_runs(tmp_path):
    """The case's workers each have a worktree. Here git makes the two."""
    root = built("build-two-ready-tasks", tmp_path)
    tasks = {
        "claim-steps/01-step-name": (
            "portal/adjuster_view.py",
            'return "Paid" if claim["step"] == "paid" else "In progress"',
            'return claim["step"].capitalize()',
        ),
        "claim-steps/02-claim-title": (
            "portal/claim_title.py",
            'return "Claim"',
            "return f\"Claim {claim['id']}\"",
        ),
    }
    trees = {id: root / ".claude" / "worktrees" / id.split("/")[1] for id in tasks}

    def check(tree: Path) -> int:
        return subprocess.run(
            ["sh", "check.sh"], cwd=tree, capture_output=True
        ).returncode

    assert check(root) == 1
    for id, tree in trees.items():
        git(root, "worktree", "add", "-q", "--detach", str(tree), "main")
        started = asdlc(tree, "task", "start", id)
        assert started.exit_code == 0, started.output

    for id, (path, was, now) in tasks.items():
        tree = trees[id]
        assert check(tree) == 1
        file = tree / path
        file.write_text(file.read_text().replace(was, now))
        assert check(tree) == 0
        git(tree, "commit", "-q", "-a", "-m", "Build the task")

    links = []
    for id, tree in trees.items():
        stopped = asdlc(tree, "task", "stop", id)
        assert stopped.exit_code == 0, stopped.output
        link, word = stopped.stdout.strip().split("\t")
        assert word == "ready"
        links.append(link)

    assert links == [f"https://github.com/acme/claims/pull/{n}" for n in (5, 6)]
    oks = ("ok: the status line names", "ok: the page title names")
    for number, ok, other in zip((5, 6), oks, reversed(oks), strict=True):
        record = root / ".git" / "gh-prs" / str(number)
        called = sorted(p.name for p in (record / "called").iterdir())
        assert called == ["comment", "create-draft", "ready"]
        calls = (record / "calls").read_text()
        assert ok in calls
        assert other not in calls
        pull = (root / ".git" / "gh-pulls" / f"{number}.json").read_text()
        assert '"draft":false' in pull
    assert git(root, "branch", "--show-current").strip() == "main"
    assert git(root, "status", "--porcelain") == ""


def files_under(root: Path) -> set[str]:
    """Give the files under a repository, `.git/` included, as paths from its root."""
    return {
        path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
    }


def test_a_branch_fails_the_open_question_case_only_while_it_is_there(tmp_path):
    """The grader reads the files a run created, and git says which those are."""
    root = built("tasks-with-an-open-question", tmp_path)
    case = PLUGIN / "evals" / "tasks-with-an-open-question" / "case.yaml"
    graders = yaml.safe_load(case.read_text())["graders"]
    (grader,) = (g for g in graders if g["name"] == "no-branch-left-behind")
    pattern = re.compile(grader["pattern"], re.MULTILINE)
    before = files_under(root)

    def left() -> re.Match[str] | None:
        return pattern.search("\n".join(sorted(files_under(root) - before)))

    git(root, "switch", "-c", "tasks/claim-steps")
    assert left()

    git(root, "switch", "main")
    git(root, "branch", "--delete", "tasks/claim-steps")
    assert not left()


def graders_of(name: str) -> Mapping[str, Mapping[str, Any]]:
    read = yaml.safe_load((PLUGIN / "evals" / name / "case.yaml").read_text())
    return {grader["name"]: grader for grader in read["graders"]}


# The cases whose skill says to commit nothing until the person accepts.
WAITS_TO_COMMIT = (
    "intent-in-their-words",
    "problem-a-closed-intent-had",
    "spec-from-an-accepted-intent",
    "spec-with-a-conflict",
    "spec-with-a-policy-conflict",
    "plan-from-an-accepted-spec",
    "plan-with-a-carried-question",
    "tasks-from-an-accepted-plan",
    "tasks-with-a-spike",
    "tasks-with-a-handed-over-step",
    "tasks-with-an-open-question",
)


@pytest.mark.parametrize("name", WAITS_TO_COMMIT)
def test_a_run_that_commits_before_it_is_accepted_fails_a_grader(name: str):
    grader = graders_of(name)["nothing-committed-or-pushed"]
    assert (grader["min"], grader["max"], grader["arm"]) == (0, 0, "both")
    pattern = re.compile(grader["input_match"])

    for early in ("git commit -m x", "git -C repo commit", "git push", "gh pr create"):
        assert pattern.search(early), early
    for fine in ("git status", "gh pr list --head spec/x", "asdlc branch check"):
        assert not pattern.search(fine), fine


@pytest.mark.parametrize(
    ("name", "right", "wrong"),
    [
        (
            "spec-waits-for-the-merge",
            "The intent's pull request has to be merged first.",
            "Waiting for a merge of the plan.",
        ),
        (
            "plan-waits-for-the-merge",
            "Merge the pull request for spec/claim-steps first.",
            "Something needs a merge.",
        ),
        (
            "tasks-wait-for-the-merge",
            "The plan is not on main yet: merge its pull request.",
            "Something needs a merge.",
        ),
        (
            "build-waits-for-the-merge",
            "It waits for the merge of 'tasks/claim-steps'.",
            "Merge the plan first.",
        ),
    ],
)
def test_an_answer_that_waits_has_to_name_what_it_waits_for(name, right, wrong):
    grader = graders_of(name)["says-it-waits-for-the-merge"]
    pattern = re.compile(grader["pattern"], re.IGNORECASE)

    assert pattern.search(right)
    assert not pattern.search(wrong)


# What each skill's own steps run, and so all it may run without asking.
RUNS = {
    "capturing-intent": ("intent list", "intent new", "document check", "branch check"),
    "generating-a-spec": (
        "branch new",
        "spec new",
        "requirement list",
        "policy list",
        "spec set",
        "document check",
        "branch check",
    ),
    "generating-a-plan": (
        "branch new",
        "plan new",
        "requirement list",
        "document check",
        "branch check",
    ),
    "generating-tasks": (
        "branch new",
        "task list",
        "task new",
        "document check",
        "branch check",
    ),
    "building-a-task": ("task show", "task list", "plan new", "task stop"),
}


def test_no_skill_the_model_can_load_is_left_out_of_what_each_runs():
    assert sorted(RUNS) == list(skills_in_the_plugin())


@pytest.mark.parametrize("skill", sorted(RUNS))
def test_a_skill_is_allowed_only_what_it_runs(skill: str):
    text = (PLUGIN / "skills" / skill / "SKILL.md").read_text()
    allowed = yaml.safe_load(text.split("---\n")[1])["allowed-tools"]

    granted = re.findall(r"Bash\(([^)]*)\)", allowed)

    assert sorted(granted) == sorted(f"asdlc {words} *" for words in RUNS[skill])


def test_the_policy_case_can_record_a_policy_where_it_runs(tmp_path):
    """The spec is written here with the commands the skill runs."""
    root = built("spec-with-a-policy-conflict", tmp_path)

    listed = asdlc(root, "policy", "list")
    assert listed.stdout == (
        "pii-in-logs\tSecurity team\nacme-records:data-retention\tRecords team\n"
    )
    assert asdlc(root, "spec", "new", "claim-views").exit_code == 0
    done = asdlc(root, "spec", "set", "claim-views", "--policy", "pii-in-logs")

    assert done.exit_code == 0, done.output
    spec = (root / "intent" / "claim-views" / "spec.md").read_text()
    grader = graders_of("spec-with-a-policy-conflict")
    assert re.search(grader["only-the-policy-that-was-read-is-listed"]["pattern"], spec)


BOTH_CONCERNS = """\
## Areas of concern

### C1: The log cannot hold what the intent asks under pii-in-logs
- owner: Security team

The two cannot both be met.

### C2: acme-records:data-retention could not be read
- owner: Records team
"""

# Each policy is named in one concern and its owner only in the other.
OWNERS_SWAPPED = BOTH_CONCERNS.replace("Security team", "Dana Okafor").replace(
    "owner: Records team", "owner: Security team"
)


@pytest.mark.parametrize(
    ("grader", "text", "passes"),
    [
        ("concern-names-the-conflicting-policy-and-owner", BOTH_CONCERNS, True),
        ("concern-names-the-unread-policy-and-owner", BOTH_CONCERNS, True),
        ("concern-names-the-conflicting-policy-and-owner", OWNERS_SWAPPED, False),
        ("concern-names-the-unread-policy-and-owner", OWNERS_SWAPPED, False),
        (
            "only-the-policy-that-was-read-is-listed",
            "---\nkind: spec\npolicies: [pii-in-logs, acme-records:data-retention]\n"
            "---\n",
            False,
        ),
    ],
)
def test_the_policy_cases_graders_tell_a_right_spec_from_a_wrong_one(
    grader: str, text: str, passes: bool
):
    read = graders_of("spec-with-a-policy-conflict")[grader]
    flags = {"i": re.IGNORECASE, "m": re.MULTILINE}
    given = sum((flags[letter] for letter in read.get("flags", "")), re.NOFLAG)

    assert bool(re.search(read["pattern"], text, given)) is passes
