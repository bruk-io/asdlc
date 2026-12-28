"""The command end to end: real files and a real git repository, run in process.

The grammar is `asdlc <noun> <verb> [target] [flags]`.
"""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
from click.testing import CliRunner

from asdlc.cli import cli
from asdlc.io.git import fetch_branch
from asdlc.presentation import hook
from tests.conftest import (
    ACCEPTED,
    UNREADABLE,
    calls,
    commit_files,
    dangling,
    folder,
    git,
    narrow_clone,
    not_utf8,
    pull_row,
    ran_without_traceback,
    second_clone,
    task_text,
    write_pulls,
)


def run(*args: object, input: str | None = None):
    return CliRunner().invoke(cli, [str(arg) for arg in args], input=input)


def test_the_bare_program_lists_the_nouns_and_a_bare_noun_its_verbs():
    for noun in ("branch", "document", "hook", "requirement"):
        assert noun in run().output
    assert "list" in run("requirement").output
    assert "show" in run("requirement").output


@pytest.mark.parametrize("help_flag", ["-h", "--help"])
def test_help_works_on_the_program_and_on_any_command(help_flag):
    assert run(help_flag).exit_code == 0
    assert "id, state, title" in run("requirement", "list", help_flag).output


def test_version_prints_the_version_alone():
    done = run("version")
    assert (done.exit_code, done.stdout.strip()) == (0, "2.0.4.dev0")


@pytest.mark.parametrize(
    "flags", [["-q"], ["-v"], ["--no-color"], ["--no-input"], ["--root", "."]]
)
def test_version_takes_each_universal_flag_and_prints_the_version_alone(flags):
    done = run("version", *flags)
    assert (done.exit_code, done.stdout) == (0, run("version").stdout)


def test_version_as_json_is_one_object():
    done = run("version", "--json")
    assert done.exit_code == 0
    assert json.loads(done.stdout) == {"version": run("version").stdout.strip()}


def test_version_help_lists_every_universal_flag():
    done = run("version", "-h")
    assert done.exit_code == 0
    for flag in ("-h", "--json", "-q", "-v", "--no-color", "--no-input", "--root"):
        assert flag in done.stdout


def test_document_check_prints_nothing_when_clean(example):
    done = run("document", "check", "--root", example)
    assert (done.exit_code, done.stdout) == (0, "")


def test_verbose_puts_diagnostics_on_stderr_only(example):
    done = run("document", "check", "--root", example, "-v")
    assert (done.stdout, "read 11 documents" in done.stderr) == ("", True)


def broken(repository):
    (repository / "intent" / "claims" / "spec.md").write_text("---\nkind: plan\n---\n")
    return repository


@pytest.mark.parametrize(
    "command", [("document", "check"), ("requirement", "list")], ids=" ".join
)
def test_a_root_that_does_not_exist_is_refused_by_name(tmp_path, command):
    missing = tmp_path / "no-such-folder"
    result = run(*command, "--root", missing)
    assert result.exit_code == 2
    assert str(missing) in result.stderr
    assert result.stdout == ""


CHECK_AND_LIST = [("document", "check"), ("requirement", "list")]


def nested_project(repository):
    """Put a folder with an `intent/` of its own below the repository's top."""
    folder = repository / "examples" / "one"
    intent = folder / "intent" / "refunds"
    intent.mkdir(parents=True)
    (intent / "intent.md").write_text(
        "---\nkind: intent\nauthor: a\n---\n# Intent: refunds\n"
    )
    (intent / "spec.md").write_text(
        "---\nkind: spec\n---\n# Spec: refunds\n### R1: money goes back\n"
    )
    return folder


@pytest.mark.parametrize("command", CHECK_AND_LIST, ids=" ".join)
@pytest.mark.parametrize(
    ("below", "why"),
    [
        ("intent/claims", "below the repository's top"),
        ("examples/one", "below the repository's top"),
        (".git", "inside git's own folder"),
    ],
)
def test_a_bare_run_away_from_the_top_is_refused(
    repository, monkeypatch, command, below, why
):
    nested_project(repository)
    monkeypatch.chdir(repository / below)
    result = run(*command)
    assert result.exit_code == 2
    assert why in result.stderr
    assert result.stdout == ""


def test_a_named_folder_below_the_top_has_its_own_documents_read(
    repository, monkeypatch
):
    folder = nested_project(repository)
    commit_files(repository, {}, "refunds, accepted")
    monkeypatch.chdir(folder)
    listed = run("requirement", "list", "--root", ".")
    assert listed.exit_code == 0
    assert listed.stdout.split("\t")[0] == "refunds.R1"
    checked = run("document", "check", "--root", folder, "-v")
    assert f"read 2 documents under {folder}/intent" in checked.stderr


@pytest.mark.parametrize("named", [False, True], ids=["bare", "named"])
def test_a_repository_with_no_intent_folder_passes(repository, monkeypatch, named):
    shutil.rmtree(repository / "intent")
    monkeypatch.chdir(repository)
    result = run("document", "check", *(["--root", repository] if named else []))
    assert (result.exit_code, result.stdout, result.stderr) == (0, "", "")


def test_document_check_fails_with_one_finding_per_line(repository):
    done = run("document", "check", "--root", broken(repository))
    assert done.exit_code == 1
    path, rule, message = done.stdout.strip().split("\t")
    assert (path, rule) == ("intent/claims/spec.md", "kind")
    assert "kind: spec" in message


def test_document_check_as_json_and_as_identifiers(repository):
    found = json.loads(
        run("document", "check", "--json", "--root", broken(repository)).stdout
    )
    assert [(f["path"], f["rule"]) for f in found] == [
        ("intent/claims/spec.md", "kind")
    ]
    quiet = run("document", "check", "-q", "--root", repository)
    assert quiet.stdout.strip() == "intent/claims/spec.md"


def test_document_check_takes_one_intent_as_its_target(example):
    assert run("document", "check", "claims-status", "--root", example).exit_code == 0
    done = run("document", "check", "nothing", "--root", example)
    assert done.exit_code == 3
    assert "no intent 'nothing'" in done.stderr
    assert "claims-status" in done.stderr


def test_intent_list_and_show_read_a_closed_intent_as_closed(example, tmp_path):
    root = tmp_path / "claims"
    shutil.copytree(example, root)
    (root / "intent" / "claims-status" / "closed.md").write_text(
        "---\nkind: closed\nauthor: a\n---\n# Closed: claims\n## Why\nNo.\n"
    )
    listed = run("intent", "list", "--root", root).stdout.splitlines()
    stages = {line.split("\t")[0]: line.split("\t")[1] for line in listed}
    assert stages["claims-status"] == "closed"
    assert stages["live-status"] != "closed"
    shown = run("intent", "show", "claims-status", "--root", root).stdout
    assert "stage\tclosed\n" in shown


SMALL_PLAN = "---\nkind: plan\n---\n### Step 1: refunds\n- delivers: R1\n"


def small_intent(repository: Path, folder: str) -> Path:
    """Commit an intent with a spec and a plan, and no task, to main."""
    root = repository / folder
    intent = f"{folder}intent/refunds"
    commit_files(
        repository,
        {
            f"{intent}/intent.md": "---\nkind: intent\nauthor: a\n---\n",
            f"{intent}/spec.md": "---\nkind: spec\n---\n### R1: money goes back\n",
            f"{intent}/plan.md": SMALL_PLAN,
        },
        "refunds, accepted",
    )
    return root


def states(root: Path) -> dict[str, str]:
    """Give what each of the four commands says of the small intent."""
    rows = json.loads(run("requirement", "list", "--json", "--root", root).stdout)
    listed = json.loads(run("intent", "list", "--json", "--root", root).stdout)
    shown = run("requirement", "show", "refunds.R1", "--json", "--root", root)
    one = run("intent", "show", "refunds", "--json", "--root", root)
    return {
        "requirement list": {r["id"]: r["state"] for r in rows}["refunds.R1"],
        "requirement show": json.loads(shown.stdout)["state"],
        "intent list": {i["slug"]: i["stage"] for i in listed}["refunds"],
        "intent show": json.loads(one.stdout)["stage"],
    }


UNBUILT = {
    "requirement list": "planned",
    "requirement show": "planned",
    "intent list": "plan",
    "intent show": "plan",
}


@pytest.mark.parametrize("folder", ["", "examples/one/"], ids=["top", "below"])
def test_a_small_intent_reads_as_built_once_its_change_is_merged(repository, folder):
    root = small_intent(repository, folder)
    git(repository, "switch", "-q", "-c", "change/refunds")
    commit_files(repository, {"api/refunds.py": "pass\n"}, "refunds")
    git(repository, "switch", "-q", "main")
    assert states(root) == UNBUILT

    git(repository, "merge", "-q", "--no-ff", "--no-edit", "change/refunds")

    assert states(root) == dict.fromkeys(UNBUILT, "built")


def test_a_root_below_the_top_counts_its_own_documents_as_documents(repository):
    root = small_intent(repository, "examples/one/")
    git(repository, "switch", "-q", "-c", "change/refunds")
    plan = "examples/one/intent/refunds/plan.md"
    commit_files(repository, {plan: SMALL_PLAN + "more\n"}, "the plan")
    git(repository, "switch", "-q", "main")
    git(repository, "merge", "-q", "--no-ff", "--no-edit", "change/refunds")

    assert states(root) == UNBUILT


@pytest.mark.parametrize("folder", ["", "examples/one/"], ids=["top", "below"])
def test_a_merge_of_a_tasks_plan_alone_builds_nothing(repository, folder):
    git(repository, "config", "asdlc.gh", str(repository.parent / "no-gh"))
    root = small_intent(repository, folder)
    task = f"{folder}intent/refunds/tasks/01-pay"
    commit_files(repository, {f"{task}/task.md": task_text(1, "R1", 1, "pay")}, "cut")
    git(repository, "switch", "-q", "-c", "task/refunds/01-pay")
    commit_files(repository, {f"{task}/plan.md": "---\nkind: plan\n---\n"}, "plan")
    git(repository, "switch", "-q", "main")
    git(repository, "merge", "-q", "--no-ff", "--no-edit", "task/refunds/01-pay")

    def said(*words: str) -> str:
        done = run(*words, "--json", "--root", root)
        assert done.exit_code == 0, done.stderr
        return done.stdout

    listed = {one["id"]: one["state"] for one in json.loads(said("task", "list"))}
    assert listed["refunds/01-pay"] == "ready"
    assert json.loads(said("task", "show", "refunds/01-pay"))["state"] == "ready"
    stages = {one["slug"]: one["stage"] for one in json.loads(said("intent", "list"))}
    assert stages["refunds"] == "tasks"
    assert json.loads(said("intent", "show", "refunds"))["stage"] == "tasks"
    found = json.loads(said("requirement", "list"))
    assert {one["id"]: one["state"] for one in found}["refunds.R1"] == "in tasks"


def read_as(root: Path) -> dict[str, object]:
    """Give what the listing and `requirement show` say of `refunds.R1`."""

    def out(*words: str) -> str:
        done = run("requirement", *words, "--root", root)
        assert done.exit_code == 0
        return done.stdout

    everything = json.loads(out("list", "--all", "--json"))
    shown = json.loads(out("show", "refunds.R1", "--json"))
    return {
        "list": out("list", "-q").split(),
        "list --json": [r["id"] for r in json.loads(out("list", "--json"))],
        "list --all": out("list", "--all").split("\t")[1],
        "list --all --json": [(r["state"], r["progress"]) for r in everything],
        "show": out("show", "refunds.R1").split("state\t")[1].split("\n")[0],
        "show --json": (shown["state"], shown["progress"]),
    }


def reads(state: str, listed: list[str]) -> dict[str, object]:
    return {
        "list": listed,
        "list --json": listed,
        "list --all": state,
        "list --all --json": [(state, state)],
        "show": state,
        "show --json": (state, state),
    }


@pytest.mark.parametrize("folder", ["", "examples/one/"], ids=["top", "below"])
def test_a_requirement_is_not_accepted_until_its_spec_is_on_main(repository, folder):
    root = repository / folder
    spec = f"{folder}intent/refunds/spec.md"
    text = "---\nkind: spec\n---\n# Spec: refunds\n### R1: money goes back\n"
    (repository / spec).parent.mkdir(parents=True)
    (repository / spec).write_text(text)
    assert read_as(root) == reads("not accepted", [])

    git(repository, "switch", "-q", "-c", "spec/refunds")
    commit_files(repository, {spec: text}, "refunds spec")
    assert read_as(root) == reads("not accepted", [])

    git(repository, "switch", "-q", "main")
    git(repository, "merge", "-q", "--no-ff", "--no-edit", "spec/refunds")
    assert read_as(root) == reads("approved", ["refunds.R1"])


def test_outside_a_repository_a_requirement_is_still_approved(tmp_path):
    nested_project(tmp_path)
    assert read_as(tmp_path / "examples" / "one") == reads("approved", ["refunds.R1"])


def test_requirement_list_is_what_is_in_force_unless_asked(example):
    lines = run("requirement", "list", "--root", example).stdout.strip().split("\n")
    assert "claims-status.R3" not in {line.split("\t")[0] for line in lines}
    assert all(len(line.split("\t")) == 3 for line in lines)
    everything = run("requirement", "list", "--all", "--root", example).stdout
    assert "claims-status.R3\treplaced\tStatus refreshes" in everything


def test_flags_may_come_before_or_after(example):
    after = run("requirement", "list", "--root", example, "--all").stdout
    before = run("requirement", "list", "--all", "--root", example).stdout
    assert after == before


def test_requirement_list_quiet_is_identifiers_and_json_is_one_array(example):
    ids = run("requirement", "list", "-q", "--root", example).stdout.split()
    assert "live-status.R1" in ids
    rows = json.loads(run("requirement", "list", "--json", "--root", example).stdout)
    assert {row["id"] for row in rows} == set(ids)
    assert (
        json.loads(run("requirement", "list", "--json", "-q", "--root", example).stdout)
        == ids
    )


def test_requirement_show_gives_one_in_full_with_its_lineage(example):
    done = run("requirement", "show", "live-status.R1", "--root", example)
    assert done.exit_code == 0
    lines = done.stdout.strip().split("\n")
    assert lines[0] == "id\tlive-status.R1"
    assert lines[-2:] == ["lineage\tclaims-status.R3", "lineage\tlive-status.R1"]
    document = json.loads(
        run("requirement", "show", "live-status.R1", "--json", "--root", example).stdout
    )
    assert document["lineage"] == ["claims-status.R3", "live-status.R1"]


def test_a_requirement_that_matches_nothing_is_status_3(example):
    done = run("requirement", "show", "nothing.R1", "--root", example)
    assert (done.exit_code, done.stdout) == (3, "")
    assert done.stderr.startswith("Error: no requirement 'nothing.R1'")
    assert "<intent>.R<number>" in done.stderr


def test_bad_usage_is_status_2(example):
    assert run("requirement", "show", "--root", example).exit_code == 2
    assert run("requirement", "list", "--nonsense").exit_code == 2
    assert run("requirement", "list", "one", "two").exit_code == 2


def spec_and_code(repository):
    git(repository, "switch", "-q", "-c", "spec/claims")
    (repository / "intent" / "claims" / "spec.md").write_text("---\nkind: spec\n---\n")
    (repository / "app.py").write_text("print('too early')\n")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "spec and code")
    return repository


def test_branch_check_judges_the_current_branch(repository):
    done = run("branch", "check", "--root", spec_and_code(repository))
    assert done.exit_code == 1
    verdict, path, reason = done.stdout.strip().split("\t")
    assert (verdict, path) == ("deny", "app.py")
    assert reason.startswith("this branch adds a spec")


def test_branch_check_takes_a_branch_as_its_target(repository):
    spec_and_code(repository)
    git(repository, "switch", "-q", "main")
    assert run("branch", "check", "--root", repository).stdout == ""
    named = run("branch", "check", "spec/claims", "--json", "--root", repository)
    assert named.exit_code == 1
    assert [r["path"] for r in json.loads(named.stdout)] == ["app.py"]


def test_a_branch_that_matches_nothing_is_status_3(repository):
    done = run("branch", "check", "nothing", "--root", repository)
    assert (done.exit_code, "no branch 'nothing'" in done.stderr) == (3, True)


def test_no_repository_is_status_4(tmp_path):
    done = run("branch", "check", "--root", tmp_path)
    assert done.exit_code == 4
    assert "not a git repository with a main branch" in done.stderr


def cut_from_main(remote) -> Path:
    """Give a `--depth 1` clone on a branch that has no merge base with main."""
    clone = narrow_clone(remote, "depth-1")
    git(clone, "switch", "-q", "-c", "spec/claims")
    commit_files(clone, {"app.py": "1\n"}, "code")
    seeder = remote.parent / "seeder"
    commit_files(seeder, {"newer.txt": "newer\n"}, "main moves on")
    git(seeder, "push", "-q", "origin", "main")
    git(clone, "fetch", "-q", "--depth", "1", "origin")
    return clone


@pytest.mark.parametrize("flags", [(), ("--json",), ("-q",)])
def test_branch_check_refuses_when_the_diff_fails(remote, flags):
    done = run("branch", "check", *flags, "--root", cut_from_main(remote))
    assert (done.exit_code, done.stdout) == (1, "")
    assert "what 'spec/claims' changes against origin/main" in done.stderr
    assert "no merge base" in done.stderr


def test_branch_check_passes_a_branch_that_changes_nothing(repository):
    git(repository, "switch", "-q", "-c", "spec/claims")
    done = run("branch", "check", "--root", repository)
    assert (done.exit_code, done.stdout, done.stderr) == (0, "", "")


def test_branch_new_starts_a_branch_and_prints_its_name(repository):
    done = run("branch", "new", "spec/claims", "--root", repository)
    assert (done.exit_code, done.stdout.strip()) == (0, "spec/claims")
    assert git(repository, "branch", "--show-current").strip() == "spec/claims"


def test_branch_new_refuses_until_what_it_builds_on_is_merged(repository):
    done = run("branch", "new", "plan/claims", "--root", repository)
    assert (done.exit_code, done.stdout) == (1, "")
    assert "intent/claims/spec.md is not on main yet" in done.stderr
    assert git(repository, "branch", "--show-current").strip() == "main"


def test_branch_new_says_so_when_git_refuses(repository):
    run("branch", "new", "spec/claims", "--root", repository)
    done = run("branch", "new", "spec/claims", "--root", repository)
    assert (done.exit_code, "already exist" in done.stderr) == (1, True)


def guard_hook(cwd, command: str) -> dict:
    payload = {"tool_name": "Bash", "cwd": str(cwd), "tool_input": {"command": command}}
    done = run("hook", "run", "guard", input=json.dumps(payload))
    assert done.exit_code == 0, done.output
    return json.loads(done.stdout) if done.stdout else {}


def test_the_guard_hook_refuses_a_push_when_the_diff_fails(remote):
    denied = guard_hook(cut_from_main(remote), "git push")["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny"
    reason = denied["permissionDecisionReason"]
    assert "what 'spec/claims' changes against origin/main" in reason
    assert "no merge base" in reason


def test_the_guard_hook_allows_a_push_of_a_branch_that_changes_nothing(repository):
    git(repository, "switch", "-q", "-c", "spec/claims")
    assert guard_hook(repository, "git push origin spec/claims") == {}


def test_the_guard_hook_refuses_a_push_the_guard_denies(repository):
    spec_and_code(repository)
    denied = guard_hook(repository, "git push origin spec/claims")["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny"
    assert "- app.py: this branch adds a spec" in denied["permissionDecisionReason"]


def test_the_guard_hook_lets_a_marked_change_be_pushed(repository):
    git(repository, "switch", "-qc", "archive/claims")
    git(repository, "rm", "-q", "intent/claims/intent.md")
    git(repository, "commit", "-qm", "Archive the claims intent")
    assert guard_hook(repository, "git push origin archive/claims") == {}


def test_the_guard_hook_follows_git_dash_c_to_the_repository(
    repository, tmp_path_factory
):
    spec_and_code(repository)
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    assert guard_hook(elsewhere, "git push") == {}
    assert "hookSpecificOutput" in guard_hook(elsewhere, f"git -C {repository} push")


def test_the_guard_hook_is_silent_for_an_allowed_push_and_for_other_commands(
    repository,
):
    assert guard_hook(repository, "git push origin main") == {}
    spec_and_code(repository)
    assert guard_hook(repository, "git status") == {}
    assert guard_hook(repository, "git commit -m 'git push later'") == {}


NOTE = "intent/claims/noté.md"


def note_and_code_on_a_task(repository):
    task = "intent/claims/tasks/01-endpoint/task.md"
    commit_files(repository, {task: task_text(1, "R1", 2, "the endpoint")}, "task")
    git(repository, "switch", "-q", "-c", "task/claims/01-endpoint")
    commit_files(repository, {NOTE: "a note\n", "app.py": "ok = True\n"}, "build")
    return repository


def test_branch_check_judges_a_document_whose_name_is_not_ascii(repository):
    done = run("branch", "check", "--root", note_and_code_on_a_task(repository))

    assert done.exit_code == 1, done.output
    verdict, path, _ = done.stdout.strip().split("\t")
    assert (verdict, path) == ("deny", NOTE)


def test_the_guard_hook_judges_a_document_whose_name_is_not_ascii(repository):
    note_and_code_on_a_task(repository)

    pushed = guard_hook(repository, "git push origin task/claims/01-endpoint")

    denied = pushed["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny"
    assert f"- {NOTE}: " in denied["permissionDecisionReason"]


def test_archiving_a_document_whose_name_is_not_ascii_is_marked(repository):
    commit_files(repository, {NOTE: "a note\n"}, "note")
    git(repository, "switch", "-q", "-c", "archive/claims")
    git(repository, "rm", "-q", NOTE)
    git(repository, "commit", "-q", "-m", "archive")

    done = run("branch", "check", "--root", repository)

    assert done.exit_code == 0, done.output
    verdict, path, _ = done.stdout.strip().split("\t")
    assert (verdict, path) == ("mark", NOTE)


@pytest.mark.parametrize(
    "command",
    [
        "(git push)",
        "if true; then git push; fi",
        "true & git push",
        "time git push",
        "env git push",
    ],
)
def test_the_guard_hook_judges_a_push_behind_shell_syntax(repository, command):
    spec_and_code(repository)
    denied = guard_hook(repository, command)["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny"


def test_the_guard_hook_judges_a_second_push_after_one_it_passes_over(
    repository, tmp_path_factory
):
    spec_and_code(repository)
    other = tmp_path_factory.mktemp("other")
    git(other, "init", "-q", "-b", "main")
    commit_files(other, {"README.md": "mine\n"}, "first")
    assert guard_hook(repository, f"git -C {other} push") == {}
    denied = guard_hook(repository, f"git -C {other} push; git push")
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"


def denial(cwd, command: str) -> str:
    """Give the reason the guard hook refuses a command with."""
    said = guard_hook(cwd, command)["hookSpecificOutput"]
    assert said["permissionDecision"] == "deny"
    return said["permissionDecisionReason"]


def second_checkout(repository, tmp_path_factory) -> Path:
    """Copy the repository, and leave the copy on a branch the guard denies."""
    other = tmp_path_factory.mktemp("second") / "clone"
    shutil.copytree(repository, other, symlinks=True)
    spec_and_code(other)
    return other


def test_the_guard_hook_judges_a_push_after_a_cd_where_it_leads(
    repository, tmp_path_factory
):
    other = second_checkout(repository, tmp_path_factory)

    assert "- app.py: " in denial(repository, f"cd {other} && git push")
    assert guard_hook(other, f"cd {repository} && git push") == {}


@pytest.mark.parametrize(
    "command",
    [
        "cd .git && git push",
        "cd .git/hooks; git push",
        "git switch spec/claims && cd .git && git push",
        "x=`true && cd /tmp && pwd`; git push",
    ],
)
def test_the_guard_hook_still_judges_a_push_from_the_checkout(repository, command):
    spec_and_code(repository)
    denied = guard_hook(repository, command)["hookSpecificOutput"]

    assert denied["permissionDecision"] == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "cd {away} && git --git-dir={repo}/.git push",
        "cd {away} && git --git-dir {repo}/.git push origin spec/claims",
        "cd {away} && git --git-dir={repo}/.git --work-tree={repo} push",
        "cd {away} && git --work-tree={repo} --git-dir={repo}/.git push",
        "cd {away} && GIT_DIR={repo}/.git git push",
        "cd {away} && GIT_DIR={repo}/.git GIT_WORK_TREE={repo} git push",
        "cd {away} && env GIT_DIR={repo}/.git git push",
        "export GIT_DIR={repo}/.git && cd {away} && git push",
        "cd {away} && git --git-dir={repo}/.git push && git push",
    ],
)
def test_the_guard_hook_keeps_judging_here_when_a_repository_is_named(
    repository, tmp_path_factory, command
):
    spec_and_code(repository)
    away = tmp_path_factory.mktemp("away")

    assert "- app.py: " in denial(
        repository, command.format(away=away, repo=repository)
    )


def test_the_guard_hook_refuses_a_line_when_one_of_its_pushes_is_denied(
    repository, tmp_path_factory
):
    other = second_checkout(repository, tmp_path_factory)
    first = f"cd {repository} && git push"

    assert guard_hook(repository, first) == {}
    assert "- app.py: " in denial(repository, f"{first}; cd {other} && git push")


@pytest.mark.parametrize(
    ("command", "written"),
    [
        ("cd nowhere && git push", "nowhere"),
        ("git -C nowhere push", "nowhere"),
        ('git -C "$DIR" push', "$DIR"),
    ],
)
def test_the_guard_hook_refuses_a_push_whose_folder_it_cannot_work_out(
    tmp_path, command, written
):
    reason = denial(tmp_path, command)

    assert f"could not be worked out from '{written}'" in reason
    assert "`git -C <absolute path> push`" in reason


def test_the_guard_hook_names_a_switch_beside_a_folder_it_cannot_work_out(repository):
    reason = denial(repository, 'cd "$DIR" && git switch x; cd - && git push')

    assert "could not be worked out from '-'" in reason
    assert "'git switch x' comes before the push" in reason


def test_the_guard_hook_judges_a_cd_to_a_folder_under_home(
    repository, tmp_path_factory, monkeypatch
):
    other = second_checkout(repository, tmp_path_factory)
    monkeypatch.setenv("HOME", str(other.parent))

    assert "- app.py: " in denial(repository, "cd ~/clone && git push")


@pytest.mark.parametrize("head", [["main"], ["--detach", "main"]], ids=str)
def test_the_guard_hook_judges_the_branch_sent_from_elsewhere(repository, head):
    spec_and_code(repository)
    git(repository, "switch", "-q", *head)

    reason = denial(repository, "git push origin spec/claims")

    assert "the branch 'spec/claims' changes files" in reason
    assert "- app.py: " in reason


def test_the_guard_hook_names_every_branch_it_denies_in_one_answer(repository):
    spec_and_code(repository)
    git(repository, "branch", "spec/second")
    git(repository, "switch", "-q", "main")

    reason = denial(repository, "git push origin spec/claims spec/second typo")

    assert "the branch 'spec/claims' changes files" in reason
    assert "the branch 'spec/second' changes files" in reason
    assert "'typo' was not pushed" in reason


@pytest.mark.parametrize(
    "command",
    [
        "git push origin :old",
        "git push origin --delete old",
        "git push origin v1",
        "git push origin v1:v1",
    ],
)
def test_the_guard_hook_allows_a_deletion_and_a_tag_from_a_denied_branch(
    repository, command
):
    spec_and_code(repository)
    git(repository, "tag", "v1")

    assert guard_hook(repository, command) == {}


@pytest.mark.parametrize(
    "command",
    [
        "git push origin HEAD",
        "git push -u origin HEAD",
        "git push origin @",
        "git push --dry-run origin HEAD",
        "git push -n origin spec/claims",
    ],
)
def test_the_guard_hook_judges_head_and_a_dry_run(repository, command):
    spec_and_code(repository)

    reason = denial(repository, command)

    assert "the branch 'spec/claims' changes files" in reason


def test_the_guard_hook_does_not_map_head_to_the_upstream(repository):
    spec_and_code(repository)
    git(repository, "config", "push.default", "upstream")
    git(repository, "config", "branch.spec/claims.remote", "origin")
    git(repository, "config", "branch.spec/claims.merge", "refs/heads/other")

    assert "the branch 'spec/claims'" in denial(repository, "git push origin HEAD")
    assert "the branch 'other'" in denial(repository, "git push")


def test_the_guard_hook_sends_no_branch_for_head_on_a_detached_head(repository):
    spec_and_code(repository)
    git(repository, "switch", "-q", "--detach")

    assert guard_hook(repository, "git push origin HEAD") == {}


@pytest.mark.parametrize(
    "command",
    [
        "git push origin 'HEAD:$B'",
        "git push origin HEAD:\\$B",
        "git push --delete --no-delete",
        "git push --tags --no-tags",
    ],
)
def test_the_guard_hook_judges_the_branch_checked_out_for_words_it_cannot_take(
    repository, command
):
    spec_and_code(repository)

    assert "the branch 'spec/claims'" in denial(repository, command)


@pytest.mark.parametrize(
    ("command", "cause"),
    [
        ("git push origin HEAD:$B", "'HEAD:$B' holds a variable"),
        ('git push origin "$BRANCH"', "'$BRANCH' holds a variable"),
        (
            "git push origin $(git branch --show-current)",
            "'$(git branch --show-current)' holds a variable or a command",
        ),
        (
            "git push origin `git branch --show-current`",
            "'`git branch --show-current`' holds a variable or a command",
        ),
        ("git switch main && git push", "'git switch main' comes before"),
        ("git checkout main; git push origin HEAD", "'git checkout main' comes"),
        ('cd "$DIR" && git switch x; cd - && git push', "'git switch x' comes"),
    ],
)
def test_the_guard_hook_refuses_a_push_that_does_not_say_what_it_sends(
    repository, command, cause
):
    reason = denial(repository, command)

    assert "the line does not say what the push sends" in reason
    assert cause in reason


@pytest.mark.parametrize(
    "command",
    [
        "git switch main && git push origin main",
        "git push && git switch main",
        "git -C {other} switch -q main && git push",
        "cd {other} && git checkout main; cd {here} && git push",
    ],
)
def test_the_guard_hook_judges_a_push_that_no_switch_can_change(
    repository, tmp_path_factory, command
):
    other = tmp_path_factory.mktemp("other")
    git(other, "init", "-q")
    spec_and_code(repository)
    command = command.format(other=other, here=repository)

    assert "does not say" not in str(guard_hook(repository, command))


def test_the_guard_hook_names_a_refused_push_and_a_denied_one_at_once(repository):
    spec_and_code(repository)

    reason = denial(repository, 'git push origin spec/claims; git push origin "$B"')

    assert "the branch 'spec/claims'" in reason
    assert "'$B' holds a variable" in reason


def test_the_guard_hook_judges_a_push_to_another_name_under_that_name(repository):
    spec_and_code(repository)
    git(repository, "switch", "-q", "--detach")

    reason = denial(repository, "git push origin spec/claims:spec/other")

    assert "the branch 'spec/other' changes files" in reason


@pytest.mark.parametrize("source", ["typo", "spec/apart"])
def test_the_guard_hook_refuses_a_source_whose_changes_cannot_be_read(
    repository, source
):
    git(repository, "switch", "-q", "--orphan", "spec/apart")
    commit_files(repository, {"other.py": "1\n"}, "no history in common with main")
    git(repository, "switch", "-q", "main")

    reason = denial(repository, f"git push origin {source}")

    sent = "typo" if source == "typo" else f"refs/heads/{source}"
    assert f"'{sent}' was not pushed" in reason
    assert "its changes since main could not be read" in reason
    assert "Make the branch or fetch the history first" in reason
    assert "push as a command of its own" in reason


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git push origin",
        "git push origin spec/claims",
        "git push origin heads/spec/claims",
        "git push origin spec/claims:spec/claims",
        "git push --all origin",
        "git push --mirror origin",
    ],
)
def test_the_guard_hook_judges_a_branch_whose_name_a_tag_shares(repository, command):
    spec_and_code(repository)
    git(repository, "tag", "spec/claims", "main")

    reason = denial(repository, command)

    assert "the branch 'spec/claims' changes files" in reason
    assert "- app.py: " in reason


@pytest.fixture
def without_asdlc(tmp_path):
    """A repository whose main and history hold no document of asdlc's."""
    root = tmp_path.resolve()
    git(root, "init", "-q", "-b", "main")
    commit_files(root, {"README.md": "mine\n"}, "first")
    return root


@pytest.mark.parametrize(
    "branch",
    [
        "spec/claims",
        "plan/claims",
        "tasks/claims",
        "task/claims/01-a",
        "change/claims",
        "close/claims",
        "intent/claims",
    ],
)
def test_a_repository_without_asdlc_is_not_guarded(without_asdlc, branch):
    git(without_asdlc, "switch", "-q", "-c", branch)
    commit_files(without_asdlc, {"app.py": "1\n"}, "unrelated")
    assert guard_hook(without_asdlc, "git push") == {}
    done = run("branch", "check", "--root", without_asdlc)
    assert (done.exit_code, done.stdout, done.stderr) == (0, "", "")


@pytest.mark.parametrize(
    ("flags", "printed"), [((), ""), (("--json",), "[]\n"), (("-q",), "")]
)
def test_branch_check_without_asdlc_prints_what_a_clean_branch_does(
    without_asdlc, flags, printed
):
    git(without_asdlc, "switch", "-q", "--detach")
    done = run("branch", "check", *flags, "--root", without_asdlc)
    assert (done.exit_code, done.stdout, done.stderr) == (0, printed, "")


def test_branch_check_without_asdlc_still_wants_a_branch_and_a_main(without_asdlc):
    done = run("branch", "check", "nothing", "--root", without_asdlc)
    assert (done.exit_code, "no branch 'nothing'" in done.stderr) == (3, True)
    git(without_asdlc, "branch", "-m", "main", "trunk")
    assert run("branch", "check", "--root", without_asdlc).exit_code == 4


def test_branch_check_without_asdlc_lets_a_branch_with_no_commits_be(without_asdlc):
    git(without_asdlc, "switch", "-q", "--orphan", "gh-pages")
    done = run("branch", "check", "--root", without_asdlc)
    assert (done.exit_code, done.stdout, done.stderr) == (0, "", "")


def test_branch_check_with_asdlc_reports_a_branch_with_no_commits(repository):
    git(repository, "switch", "-q", "--orphan", "gh-pages")
    done = run("branch", "check", "--root", repository)
    assert (done.exit_code, "no branch 'gh-pages'" in done.stderr) == (3, True)


@pytest.mark.parametrize("fixture", ["repository", "without_asdlc"])
def test_branch_check_reports_a_named_branch_with_no_commits(request, fixture):
    root = request.getfixturevalue(fixture)
    git(root, "switch", "-q", "--orphan", "gh-pages")
    done = run("branch", "check", "gh-pages", "--root", root)
    assert (done.exit_code, "no branch 'gh-pages'" in done.stderr) == (3, True)


def test_the_guard_still_judges_the_branch_that_brings_asdlc_in(without_asdlc):
    git(without_asdlc, "switch", "-q", "-c", "spec/claims")
    texts = {"intent/claims/spec.md": "---\nkind: spec\n---\n", "app.py": "1\n"}
    commit_files(without_asdlc, texts, "spec and code")
    denied = guard_hook(without_asdlc, "git push")["hookSpecificOutput"]
    assert denied["permissionDecision"] == "deny"
    reason = denied["permissionDecisionReason"]
    assert "intent/claims/intent.md is not on main yet" in reason
    assert run("branch", "check", "--root", without_asdlc).exit_code == 1


def test_the_history_is_not_read_when_main_holds_documents(repository, monkeypatch):
    def read(root):
        raise AssertionError("the history was read")

    monkeypatch.setattr("asdlc.io.git.paths_held", read)
    spec_and_code(repository)
    assert "hookSpecificOutput" in guard_hook(repository, "git push")
    assert run("branch", "check", "--root", repository).exit_code == 1


def lint_hook(repository, file) -> dict:
    payload = {
        "tool_name": "Write",
        "cwd": str(repository),
        "tool_input": {"file_path": str(file)},
    }
    done = run("hook", "run", "lint", input=json.dumps(payload))
    assert done.exit_code == 0, done.output
    return json.loads(done.stdout) if done.stdout else {}


def test_the_lint_hook_tells_claude_what_is_wrong_with_the_document(repository):
    spec = repository / "intent" / "claims" / "spec.md"
    spec.write_text("---\nkind: plan\n---\n")
    context = lint_hook(repository, spec)["hookSpecificOutput"]["additionalContext"]
    assert "intent/claims/spec.md: [kind]" in context


def test_the_lint_hook_is_silent_for_a_clean_document_and_for_other_files(repository):
    assert lint_hook(repository, repository / "intent" / "claims" / "intent.md") == {}
    broken(repository)
    assert lint_hook(repository, repository / "app.py") == {}


def test_the_lint_hook_stays_out_of_a_folder_that_is_not_a_repository(
    repository, tmp_path_factory
):
    elsewhere = tmp_path_factory.mktemp("elsewhere") / "intent" / "a" / "spec.md"
    assert lint_hook(repository, elsewhere) == {}


def test_a_hook_that_matches_nothing_is_status_3():
    done = run("hook", "run", "nothing", input="{}")
    assert (
        done.exit_code,
        "The hooks are: grant, guard, lint, merge, pre-push, revoke, write"
        in done.stderr,
    ) == (3, True)
    done = run("hook", "new", "nothing")
    assert (done.exit_code, "The git hooks are: pre-push" in done.stderr) == (3, True)


def test_hook_new_installs_the_git_hook_and_prints_where(repository):
    done = run("hook", "new", "pre-push", "--root", repository)
    path = repository / ".git" / "hooks" / "pre-push"
    assert (done.exit_code, done.stdout.strip()) == (0, str(path))
    assert "\nexec asdlc hook run pre-push\n" in path.read_text()
    assert run("hook", "new", "pre-push", "--root", repository).exit_code == 0


def test_hook_new_leaves_a_hook_it_did_not_write_unless_forced(repository):
    path = repository / ".git" / "hooks" / "pre-push"
    path.write_text("#!/bin/sh\nnpm test\n")
    done = run("hook", "new", "pre-push", "--root", repository)
    assert (done.exit_code, "--force" in done.stderr) == (1, True)
    assert path.read_text() == "#!/bin/sh\nnpm test\n"
    assert (
        run("hook", "new", "pre-push", "--force", "--root", repository).exit_code == 0
    )
    assert "\nexec asdlc hook run pre-push\n" in path.read_text()


def test_the_installed_git_hook_stops_a_push_the_guard_denies(
    repository, tmp_path_factory
):
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    git(repository, "remote", "add", "origin", str(remote))
    git(repository, "push", "-q", "origin", "main")
    spec_and_code(repository)
    run("hook", "new", "pre-push", "--root", repository)
    if shutil.which("asdlc") is None:
        pytest.skip("asdlc is not on PATH, so the hook would let the push through")
    pushed = subprocess.run(
        ["git", "-C", str(repository), "push", "origin", "spec/claims"],
        capture_output=True,
        text=True,
    )
    assert pushed.returncode != 0
    assert "app.py" in pushed.stdout + pushed.stderr


@pytest.mark.parametrize("state", ["spec branch", "detached HEAD", "no main"])
def test_the_installed_git_hook_lets_a_repository_without_asdlc_push(
    without_asdlc, tmp_path_factory, state
):
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    git(without_asdlc, "remote", "add", "origin", str(remote))
    git(without_asdlc, "switch", "-q", "-c", "spec/claims")
    commit_files(without_asdlc, {"app.py": "1\n"}, "unrelated")
    source = "spec/claims"
    if state == "detached HEAD":
        git(without_asdlc, "switch", "-q", "--detach")
        source = "HEAD:refs/heads/spec/claims"
    if state == "no main":
        git(without_asdlc, "branch", "-q", "-D", "main")
    run("hook", "new", "pre-push", "--root", without_asdlc)
    if shutil.which("asdlc") is None:
        pytest.skip("asdlc is not on PATH, so the hook would let the push through")
    pushed = subprocess.run(
        ["git", "-C", str(without_asdlc), "push", "origin", source],
        capture_output=True,
        text=True,
        check=False,
    )
    assert pushed.returncode == 0, pushed.stderr
    assert git(remote, "branch", "--list", "spec/claims")


def stand_in(folder: Path, name: str, body: str) -> None:
    """Put a shell script in a folder, to run in place of a command."""
    path = folder / name
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(0o755)


@pytest.mark.parametrize("status", [0, 1, 3, 4, 130])
def test_the_git_hook_script_exits_with_the_status_of_asdlc(tmp_path, status):
    stand_in(tmp_path, "asdlc", f"exit {status}")
    done = subprocess.run(
        ["/bin/sh", "-c", hook.git_hook("pre-push")],
        env={"PATH": str(tmp_path)},
        check=False,
    )
    assert done.returncode == status


def guarded_by_git(repository: Path, remote: Path) -> Path:
    """Give the repository a remote with its main, and then the installed hook."""
    git(remote, "init", "-q", "--bare")
    git(repository, "remote", "add", "origin", str(remote))
    git(repository, "push", "-q", "origin", "main")
    run("hook", "new", "pre-push", "--root", repository)
    if shutil.which("asdlc") is None:
        pytest.skip("asdlc is not on PATH, so the hook would let the push through")
    return repository


def push(repository: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repository), "push", "origin", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def branches_of(remote: Path) -> list[str]:
    return git(remote, "for-each-ref", "--format=%(refname)").split()


@pytest.mark.parametrize(
    ("checked_out", "refspec"),
    [
        (["main"], "spec/claims"),
        (["--detach", "main"], "spec/claims"),
        (["--detach", "spec/claims"], "HEAD:refs/heads/spec/claims"),
        (["main"], "spec/claims:refs/heads/spec/other"),
    ],
    ids=["another branch", "detached HEAD", "HEAD detached", "another name"],
)
def test_a_real_push_is_judged_on_what_it_sends(
    repository, tmp_path_factory, checked_out, refspec
):
    remote = tmp_path_factory.mktemp("remote")
    guarded_by_git(repository, remote)
    spec_and_code(repository)
    git(repository, "switch", "-q", *checked_out)
    pushed = push(repository, refspec)
    assert pushed.returncode != 0
    name = "spec/other" if "other" in refspec else "spec/claims"
    assert f"the branch '{name}' changes files" in pushed.stderr
    assert "- app.py: " in pushed.stderr
    assert branches_of(remote) == ["refs/heads/main"]


@pytest.mark.parametrize("start", ["cd .git", "-C .git", "bare with worktrees"])
def test_a_real_push_from_outside_a_work_tree_is_judged(
    repository, tmp_path_factory, start
):
    remote = tmp_path_factory.mktemp("remote")
    guarded_by_git(repository, remote)
    spec_and_code(repository)
    folder = repository / ".git"
    if start == "bare with worktrees":
        beside = tmp_path_factory.mktemp("beside").resolve()
        folder = beside / "bare.git"
        git(repository, "clone", "-q", "--bare", str(repository), str(folder))
        git(folder, "remote", "set-url", "origin", str(remote))
        git(folder, "worktree", "add", "-q", str(beside / "tree"), "spec/claims")
        run("hook", "new", "pre-push", "--root", beside / "tree")
    args = ["git", "push", "origin", "spec/claims"]
    if start != "cd .git":
        args[1:1] = ["-C", str(folder)]
    pushed = subprocess.run(
        args,
        cwd=folder if start == "cd .git" else None,
        capture_output=True,
        text=True,
        check=False,
    )
    assert pushed.returncode != 0
    assert "the branch 'spec/claims' changes files" in pushed.stderr
    assert "- app.py: " in pushed.stderr
    assert branches_of(remote) == ["refs/heads/main"]


def test_a_real_push_names_every_branch_denied_and_every_one_unread(
    repository, tmp_path_factory
):
    remote = tmp_path_factory.mktemp("remote")
    guarded_by_git(repository, remote)
    spec_and_code(repository)
    git(repository, "branch", "spec/second")
    git(repository, "switch", "-q", "--orphan", "spec/apart")
    commit_files(repository, {"other.py": "1\n"}, "no history in common with main")
    pushed = push(repository, "spec/claims", "spec/second", "spec/apart")
    assert pushed.returncode != 0
    assert "the branch 'spec/claims' changes files" in pushed.stderr
    assert "the branch 'spec/second' changes files" in pushed.stderr
    assert "sent to be judged as 'spec/apart'" in pushed.stderr
    assert "could not be read" in pushed.stderr
    assert "no merge base" in pushed.stderr
    assert branches_of(remote) == ["refs/heads/main"]


@pytest.mark.parametrize("head", ["spec/claims", "detached"])
def test_a_real_deletion_and_tag_push_go_through_from_a_denied_branch(
    repository, tmp_path_factory, head
):
    remote = tmp_path_factory.mktemp("remote")
    guarded_by_git(repository, remote)
    git(remote, "branch", "old", "main")
    spec_and_code(repository)
    if head == "detached":
        git(repository, "switch", "-q", "--detach")
    git(repository, "tag", "v1")
    pushed = push(repository, ":old", "v1")
    assert pushed.returncode == 0, pushed.stderr
    assert branches_of(remote) == ["refs/heads/main", "refs/tags/v1"]


def test_a_repository_that_uses_asdlc_and_has_no_main_can_push(
    repository, tmp_path_factory
):
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    git(repository, "remote", "add", "origin", str(remote))
    spec_and_code(repository)
    git(repository, "branch", "-q", "-D", "main")
    run("hook", "new", "pre-push", "--root", repository)
    if shutil.which("asdlc") is None:
        pytest.skip("asdlc is not on PATH, so the hook would let the push through")
    pushed = push(repository, "spec/claims")
    assert pushed.returncode == 0, pushed.stderr
    assert branches_of(remote) == ["refs/heads/spec/claims"]


def known_to_git(repository):
    """Tell git who commits here, as a person's own repository does."""
    git(repository, "config", "user.name", "Dana")
    git(repository, "config", "user.email", "dana@example.com")
    return repository


def test_intent_new_records_the_start_before_it_writes_the_file(repository):
    done = run("intent", "new", "slow-claims", "--root", known_to_git(repository))
    assert (done.exit_code, done.stdout.strip()) == (
        0,
        "intent/slow-claims/intent.md",
    )
    log = git(repository, "log", "--format=%s", "main..HEAD").strip().split("\n")
    assert log == ["Start intent slow-claims"]
    assert git(repository, "diff", "--name-only", "main", "HEAD").strip() == ""
    assert "author: Dana" in (repository / done.stdout.strip()).read_text()

    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "Intent: slow claims")
    guard = run("branch", "check", "--root", repository)
    assert (guard.exit_code, guard.stdout) == (0, "")


def test_intent_new_records_one_start_however_often_it_is_asked(repository):
    run("intent", "new", "slow-claims", "--root", known_to_git(repository))
    again = run("intent", "new", "slow-claims", "--root", repository)
    assert again.exit_code == 1
    assert "already exists" in again.stderr
    assert git(repository, "rev-list", "--count", "main..HEAD").strip() == "1"


@pytest.mark.parametrize("there", [False, True], ids=["no branch", "branch there"])
def test_intent_new_writes_nothing_when_git_cannot_tell_who_commits(
    repository, monkeypatch, there
):
    if there:
        # With no commit ahead of main, the start is still to be recorded.
        git(repository, "branch", "intent/slow-claims")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    git(repository, "config", "user.useConfigOnly", "true")
    command = ("intent", "new", "slow-claims", "--author", "Dana")

    refused_leaving_all_as_it_was(repository, command, 1, "user.name and user.email")
    assert not (repository / "intent" / "slow-claims" / "intent.md").exists()


@pytest.mark.parametrize(
    "command",
    [
        ("intent", "new", "slow-claims"),
        ("spec", "new", "claims"),
        ("plan", "new", "claims"),
        ("task", "new", "claims/01-endpoint", "--step", "1", "--size", "2"),
    ],
    ids=" ".join,
)
def test_a_new_command_refuses_a_root_below_the_top_and_changes_nothing(
    repository, command
):
    folder = nested_project(known_to_git(repository))
    before = refs_and_changes(repository)

    done = run(*command, "--root", folder)

    assert (done.exit_code, done.stdout) == (2, ""), done.output
    assert f"below the repository's top, {repository}" in done.stderr
    assert refs_and_changes(repository) == before


def test_intent_new_with_no_root_writes_at_the_top(repository, monkeypatch):
    monkeypatch.chdir(known_to_git(repository))
    done = run("intent", "new", "slow-claims")
    assert (done.exit_code, done.stdout.strip()) == (
        0,
        "intent/slow-claims/intent.md",
    )
    assert (repository / done.stdout.strip()).is_file()
    branch = git(repository, "branch", "--show-current").strip()
    assert branch == "intent/slow-claims"


# Each is refused because what it would write is on main, or names no step: the
# command, its branch, a document to put on main first, the status and the reason.
REFUSED_NEW = {
    "intent new": (
        ("intent", "new", "claims"),
        "intent/claims",
        {},
        1,
        "intent/claims/intent.md already exists",
    ),
    "spec new": (
        ("spec", "new", "claims"),
        "spec/claims",
        {"intent/claims/spec.md": "---\nkind: spec\n---\n"},
        1,
        "intent/claims/spec.md already exists",
    ),
    "plan new": (
        ("plan", "new", "claims"),
        "plan/claims",
        {
            "intent/claims/spec.md": "---\nkind: spec\n---\n",
            "intent/claims/plan.md": "---\nkind: plan\n---\n",
        },
        1,
        "intent/claims/plan.md already exists",
    ),
    "task new": (
        ("task", "new", "claims/01-endpoint", "--step", "99"),
        "tasks/claims",
        {
            "intent/claims/spec.md": "---\nkind: spec\n---\n",
            "intent/claims/plan.md": "---\nkind: plan\n---\n",
        },
        2,
        "--step 99 is not a step of intent/claims/plan.md",
    ),
}


def checkout_and_branches(repository) -> tuple[str, str]:
    """Give the branch or commit checked out, and each local branch's commit."""
    named = git(repository, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if named == "HEAD":
        named = git(repository, "rev-parse", "HEAD").strip()
    return named, git(repository, "for-each-ref", "refs/heads")


def branch_with_a_commit(repository, branch):
    """Make a branch with one commit of its own, and go back to main."""
    git(repository, "switch", "-q", "-c", branch)
    git(repository, "commit", "-q", "--allow-empty", "-m", "its own")
    git(repository, "switch", "-q", "main")


def refused_leaving_all_as_it_was(repository, command, status, why):
    before = checkout_and_branches(repository)
    done = run(*command, "--root", repository)
    assert (done.exit_code, done.stdout) == (status, ""), done.output
    assert why in done.stderr
    assert checkout_and_branches(repository) == before


@pytest.mark.parametrize("there", [False, True], ids=["no branch", "branch there"])
@pytest.mark.parametrize("name", REFUSED_NEW)
def test_a_refused_new_leaves_the_checkout_and_branches(repository, name, there):
    command, branch, documents, status, why = REFUSED_NEW[name]
    if documents:
        commit_files(repository, documents, "accepted")
    if there:
        branch_with_a_commit(repository, branch)
    known_to_git(repository)

    refused_leaving_all_as_it_was(repository, command, status, why)


def test_a_refused_new_leaves_a_checkout_on_no_branch_at_its_commit(repository):
    git(repository, "switch", "-q", "--detach")
    command = ("intent", "new", "claims")

    refused_leaving_all_as_it_was(
        known_to_git(repository), command, 1, "already exists"
    )


@pytest.mark.parametrize("name", ["spec new", "plan new", "task new"])
def test_a_new_that_succeeds_ends_on_its_branch(repository, name):
    command, branch, documents, _, _ = REFUSED_NEW[name]
    # What the command is to write is left off main.
    written = f"intent/claims/{name.split()[0]}.md"
    if name == "task new":
        written = "intent/claims/tasks/01-endpoint/task.md"
        command = (*command[:-1], "1")
        documents = {
            **documents,
            "intent/claims/plan.md": (
                "---\nkind: plan\n---\n## Order of work\n### Step 1: one\n"
            ),
        }
    accepted = {path: text for path, text in documents.items() if path != written}
    if accepted:
        commit_files(repository, accepted, "accepted")

    done = run(*command, "--root", known_to_git(repository))

    assert (done.exit_code, done.stdout.strip()) == (0, written), done.output
    assert git(repository, "branch", "--show-current").strip() == branch
    assert (repository / written).is_file()


def close_claims(repository):
    """Put the closing of the `claims` intent on main."""
    closing = {"intent/claims/closed.md": "---\nkind: closed\nauthor: a\n---\n"}
    commit_files(repository, closing, "close claims")
    return known_to_git(repository)


def refs_and_changes(repository) -> tuple[str, str, str]:
    """Give what a command could leave behind: branches, the checkout and files."""
    return (
        git(repository, "for-each-ref"),
        git(repository, "branch", "--show-current"),
        git(repository, "status", "--porcelain", "--untracked-files=all"),
    )


CLAIMS_SPEC = {"intent/claims/spec.md": "---\nkind: spec\n---\n"}


def on_change_branch(repository):
    """Check out a new `change/claims`."""
    git(repository, "switch", "-q", "-c", "change/claims")
    return known_to_git(repository)


@pytest.mark.parametrize("there", [False, True], ids=["no branch", "branch there"])
def test_plan_new_on_the_change_branch_writes_there_and_makes_no_branch(
    repository, there
):
    commit_files(repository, CLAIMS_SPEC, "accepted")
    if there:
        git(repository, "branch", "plan/claims")
    on_change_branch(repository)
    refs = git(repository, "for-each-ref")

    done = run("plan", "new", "claims", "--root", repository)

    written = "intent/claims/plan.md"
    assert (done.exit_code, done.stdout.strip()) == (0, written), done.output
    assert (repository / written).is_file()
    assert git(repository, "branch", "--show-current").strip() == "change/claims"
    assert git(repository, "for-each-ref") == refs


@pytest.mark.parametrize(
    ("closed", "why"),
    [(False, "intent/claims/spec.md"), (True, "is closed")],
    ids=["no spec", "closed"],
)
def test_plan_new_on_the_change_branch_refuses_what_may_not_start(
    repository, closed, why
):
    if closed:
        commit_files(repository, CLAIMS_SPEC, "accepted")
        close_claims(repository)
    on_change_branch(repository)
    before = refs_and_changes(repository)

    done = run("plan", "new", "claims", "--root", repository)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert why in done.stderr
    assert refs_and_changes(repository) == before


@pytest.mark.parametrize(
    "command",
    [
        ("branch", "new", "spec/claims"),
        ("spec", "new", "claims"),
        ("plan", "new", "claims"),
        ("task", "new", "claims/01-endpoint", "--step", "1", "--size", "2"),
        ("intent", "new", "claims"),
        ("intent", "new", "claims-export", "--parent", "claims"),
    ],
)
def test_nothing_new_is_started_under_a_closed_intent(repository, command):
    close_claims(repository)
    before = refs_and_changes(repository)

    done = run(*command, "--root", repository)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert "the intent 'claims' is closed" in done.stderr
    assert refs_and_changes(repository) == before


def test_a_closed_slug_is_not_taken_up_again_on_a_branch_that_is_left(repository):
    git(repository, "branch", "intent/claims")
    close_claims(repository)
    before = refs_and_changes(repository)

    done = run("intent", "new", "claims", "--root", repository)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert "the intent 'claims' is closed" in done.stderr
    assert refs_and_changes(repository) == before


def test_a_closing_that_is_not_on_main_refuses_nothing(repository):
    git(repository, "switch", "-q", "-c", "close/claims")
    close_claims(repository)
    git(repository, "switch", "-q", "main")

    done = run("branch", "new", "spec/claims", "--root", repository)

    assert (done.exit_code, done.stdout.strip()) == (0, "spec/claims")


def test_a_closed_intent_can_still_have_an_archive_branch(repository):
    close_claims(repository)

    done = run("branch", "new", "archive/claims", "--root", repository)

    assert (done.exit_code, done.stdout.strip()) == (0, "archive/claims")


CLOSING = "intent/claims/closed.md"


@pytest.mark.parametrize(
    ("flags", "author"), [((), "Dana"), (("--author", "Ann"), "Ann")]
)
def test_intent_close_writes_the_closing_on_a_branch_from_main(remote, flags, author):
    done = run("intent", "close", "claims", *flags, "--root", remote)

    assert (done.exit_code, done.stdout) == (0, f"{CLOSING}\n"), done.output
    assert git(remote, "branch", "--show-current").strip() == "close/claims"
    assert git(remote, "rev-parse", "HEAD") == git(remote, "rev-parse", "main")
    written = (remote / CLOSING).read_text()
    assert f"author: {author}\n" in written
    assert "# Closed: claims\n" in written


@pytest.mark.parametrize("left", [False, True])
@pytest.mark.parametrize(
    ("slug", "reason"),
    [
        ("unknown", "intent/unknown/intent.md is not on main yet"),
        ("claims", "the intent 'claims' is closed"),
    ],
)
def test_intent_close_refuses_and_leaves_nothing(repository, slug, reason, left):
    if left:
        git(repository, "branch", f"close/{slug}")
    close_claims(repository)
    before = refs_and_changes(repository)

    done = run("intent", "close", slug, "--root", repository)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert reason in done.stderr
    assert refs_and_changes(repository) == before


def test_intent_close_names_the_open_pull_requests_of_its_slug_alone(remote, gh):
    other = pull_row("spec/claims-export", 8)
    write_pulls(gh, pull_row(ENDPOINT, 7), other)

    done = run("intent", "close", "claims", "--root", remote)

    assert (done.exit_code, done.stdout) == (0, f"{CLOSING}\n"), done.output
    assert done.stderr == f"Open pull request on {ENDPOINT}: {LINK}\n"


def test_intent_close_writes_the_closing_when_no_pull_request_is_listed(remote, gh):
    gh.fail.write_text("list\n")

    done = run("intent", "close", "claims", "--root", remote)

    assert (done.exit_code, done.stdout) == (0, f"{CLOSING}\n"), done.output
    assert "the open pull requests could not be listed" in done.stderr
    assert (remote / CLOSING).exists()


EXPORT = {"intent/claims/tasks/03-export/task.md": task_text(2, "R2", 3, "the export")}


def task_ids(root) -> list[str]:
    done = run("task", "list", "--root", root)
    assert done.exit_code == 0, done.output
    return [line.split("\t")[0] for line in done.stdout.splitlines()]


def test_what_the_remote_fixture_holds_lints_clean(remote):
    done = run("document", "check", "--root", remote)
    assert (done.exit_code, done.stdout) == (0, "")
    assert task_ids(remote) == ["claims/01-endpoint", "claims/02-panel"]


def test_a_task_on_a_branch_that_is_not_merged_is_not_listed(remote):
    git(remote, "switch", "-q", "-c", "tasks/claims")
    commit_files(remote, EXPORT, "Tasks: claims")
    git(remote, "push", "-q", "origin", "tasks/claims")
    assert task_ids(remote) == ["claims/01-endpoint", "claims/02-panel"]
    assert run("task", "show", "claims/03-export", "--root", remote).exit_code == 3


def test_the_tasks_are_the_remotes_when_the_local_main_is_behind(remote):
    other = second_clone(remote)
    commit_files(other, EXPORT, "Tasks: claims")
    git(other, "push", "-q", "origin", "main")

    assert task_ids(remote)[-1] == "claims/03-export"
    shown = run("task", "show", "claims/03-export", "--root", remote)
    assert (shown.exit_code, "the export" in shown.stdout) == (0, True)
    assert git(remote, "rev-list", "--count", "main..origin/main").strip() == "1"


def test_a_branch_another_clone_pushed_reads_as_claimed_with_no_fetch_by_hand(remote):
    git(second_clone(remote), "push", "-q", "origin", "main:task/claims/01-endpoint")
    rows = json.loads(run("task", "list", "--json", "--root", remote).stdout)
    assert {row["id"]: row["state"] for row in rows} == {
        "claims/01-endpoint": "claimed",
        "claims/02-panel": "ready",
    }
    shown = run("task", "show", "claims/01-endpoint", "--root", remote)
    assert "state\tclaimed" in shown.stdout


def test_a_fetch_that_fails_warns_and_the_tasks_are_as_last_fetched(remote):
    git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    listed = run("task", "list", "--root", remote)
    assert listed.exit_code == 0
    assert "Warning: could not fetch from the remote" in listed.stderr
    assert listed.stdout.count("\n") == 2
    shown = run("task", "show", "claims/02-panel", "--root", remote)
    assert shown.exit_code == 0
    assert "Warning: could not fetch from the remote" in shown.stderr


def test_a_root_below_the_top_lists_the_tasks_that_folder_has_on_main(remote):
    below = {
        f"examples/demo/{path}": text
        for path, text in (ACCEPTED | EXPORT).items()
        if path.startswith("intent/")
    }
    commit_files(remote, below, "an example")
    git(remote, "push", "-q", "origin", "main")
    late = remote / "examples/demo/intent/claims/tasks/04-late/task.md"
    late.parent.mkdir()
    late.write_text(task_text(1, "R1", 1, "not committed"))

    assert task_ids(remote / "examples" / "demo") == [
        "claims/01-endpoint",
        "claims/02-panel",
        "claims/03-export",
    ]
    assert task_ids(remote) == ["claims/01-endpoint", "claims/02-panel"]


def test_with_no_remote_the_tasks_are_those_on_the_local_main(repository):
    commit_files(repository, ACCEPTED, "claims, accepted")
    git(repository, "switch", "-q", "-c", "tasks/claims")
    commit_files(repository, EXPORT, "Tasks: claims")
    done = run("task", "list", "--root", repository)
    assert (done.exit_code, done.stderr) == (0, "")
    assert task_ids(repository) == ["claims/01-endpoint", "claims/02-panel"]


def test_in_a_folder_that_is_no_repository_the_tasks_are_read_from_its_files(
    tmp_path,
):
    for relative, text in (ACCEPTED | EXPORT).items():
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text(text)
    assert task_ids(tmp_path)[-1] == "claims/03-export"


def test_the_commands_that_only_read_or_lint_do_not_fetch(remote):
    git(second_clone(remote), "push", "-q", "origin", "main:task/claims/01-endpoint")
    for command in (
        ("intent", "list"),
        ("intent", "show", "claims"),
        ("requirement", "list"),
        ("document", "check"),
    ):
        assert run(*command, "--root", remote).exit_code == 0, command
        known = git(remote, "branch", "-r", "--list", "origin/task/*").strip()
        assert known == "", command
    run("task", "list", "--root", remote)
    assert git(remote, "branch", "-r", "--list", "origin/task/*").strip() != ""


# An intent the remote does not hold yet, and the documents that follow it.
AUDIT_INTENT = {"intent/audit/intent.md": "---\nkind: intent\nauthor: a\n---\n# A\n"}
AUDIT_SPEC = {"intent/audit/spec.md": "---\nkind: spec\n---\n# S\n### R1: one\n"}
AUDIT_PLAN = {
    "intent/audit/plan.md": (
        "---\nkind: plan\n---\n# P\n## Files that change\n- a.py (new)\n"
        "## Order of work\n### Step 1: the log\n- delivers: R1\n"
    )
}


def merged_elsewhere(remote: Path, texts: dict[str, str]) -> None:
    """Put documents on the remote's main from another clone, as a merge would."""
    other = second_clone(remote)
    commit_files(other, texts, "merged")
    git(other, "push", "-q", "origin", "main")


@pytest.mark.parametrize(
    ("merged", "command", "branch", "written"),
    [
        pytest.param(
            AUDIT_INTENT,
            ("spec", "new", "audit"),
            "spec/audit",
            "intent/audit/spec.md",
            id="spec-new",
        ),
        pytest.param(
            AUDIT_INTENT | AUDIT_SPEC,
            ("plan", "new", "audit"),
            "plan/audit",
            "intent/audit/plan.md",
            id="plan-new-of-an-intent",
        ),
        pytest.param(
            EXPORT,
            ("plan", "new", "claims/03-export"),
            "task/claims/03-export",
            "intent/claims/tasks/03-export/plan.md",
            id="plan-new-of-a-task",
        ),
    ],
)
def test_a_new_document_starts_on_what_was_merged_and_not_fetched(
    remote, merged, command, branch, written
):
    merged_elsewhere(remote, merged)
    done = run(*command, "--root", remote)
    assert (done.exit_code, done.stdout) == (0, f"{written}\n"), done.output
    assert git(remote, "branch", "--show-current").strip() == branch
    held = git(remote, "ls-tree", "-r", "--name-only", branch).split()
    assert set(merged) <= set(held)


def test_task_new_cuts_from_a_plan_merged_and_not_fetched(remote):
    merged_elsewhere(remote, AUDIT_INTENT | AUDIT_SPEC | AUDIT_PLAN)
    done = run("task", "new", "audit/01-log", "--step", "1", "--root", remote)
    written = "intent/audit/tasks/01-log/task.md"
    assert (done.exit_code, done.stdout) == (0, f"{written}\n"), done.output
    assert "delivers: [R1]" in (remote / written).read_text()


def test_branch_new_starts_on_what_was_merged_and_not_fetched(remote):
    merged_elsewhere(remote, AUDIT_INTENT)
    done = run("branch", "new", "spec/audit", "--root", remote)
    assert (done.exit_code, done.stdout) == (0, "spec/audit\n"), done.output
    held = git(remote, "ls-tree", "-r", "--name-only", "spec/audit").split()
    assert set(AUDIT_INTENT) <= set(held)


FETCH_FAILED = "could not fetch from the remote, so this is as of the last fetch"


@pytest.mark.parametrize(
    ("fetched", "command"),
    [
        (AUDIT_INTENT, ("spec", "new", "audit")),
        (AUDIT_INTENT | AUDIT_SPEC, ("plan", "new", "audit")),
        (
            AUDIT_INTENT | AUDIT_SPEC | AUDIT_PLAN,
            ("task", "new", "audit/01-log", "--step", "1"),
        ),
        (AUDIT_INTENT, ("branch", "new", "spec/audit")),
    ],
)
def test_when_the_fetch_fails_a_new_document_starts_on_what_was_last_fetched(
    remote, fetched, command
):
    merged_elsewhere(remote, fetched)
    git(remote, "fetch", "-q", "origin")
    git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    done = run(*command, "--root", remote)
    assert done.exit_code == 0, done.output
    assert FETCH_FAILED in done.stderr


@pytest.mark.parametrize(
    "command",
    [
        ("spec", "new", "audit"),
        ("plan", "new", "audit"),
        ("task", "new", "audit/01-log", "--step", "1"),
        ("branch", "new", "spec/audit"),
    ],
)
def test_when_the_fetch_fails_a_refusal_says_first_that_it_may_be_out_of_date(
    remote, command
):
    git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))
    done = run(*command, "-q", "--root", remote)
    assert (done.exit_code, done.stdout) == (1, ""), done.output
    warned, _, reason = done.stderr.partition(FETCH_FAILED)
    assert "cannot start" not in warned
    assert "cannot start" in reason


@pytest.mark.parametrize(
    ("command", "status", "stdout"),
    [
        (("spec", "new", "claims"), 0, "intent/claims/spec.md\n"),
        (("plan", "new", "claims"), 1, ""),
        (("task", "new", "claims/01-a", "--step", "1"), 1, ""),
        (("branch", "new", "spec/claims"), 0, "spec/claims\n"),
    ],
)
def test_with_no_remote_a_new_document_says_nothing_about_a_fetch(
    repository, command, status, stdout
):
    done = run(*command, "-v", "--root", repository)
    assert (done.exit_code, done.stdout) == (status, stdout), done.output
    assert "fetch" not in done.stderr


ENDPOINT = "task/claims/01-endpoint"
LINK = "https://example.invalid/pull/7"


def single_branch_clone(remote: Path, name: str) -> Path:
    """Give a `--single-branch` clone of the `remote` fixture's origin.

    Its `asdlc.gh` names a program that is not there, so no real `gh` is run.
    """
    folder = remote.parent / name
    gh = f"asdlc.gh={remote.parent / 'gh' / 'gh'}"
    origin = remote.parent / "origin.git"
    git(remote.parent, "clone", "-q", "--single-branch", "-c", gh, origin, folder)
    return folder


def holding_a_deleted_branch(remote: Path) -> Path:
    """Give a narrow clone that brought a task's branch in, since deleted."""
    git(remote, "push", "-q", "origin", f"main:{ENDPOINT}")
    narrow = single_branch_clone(remote, "narrow")
    assert fetch_branch(narrow, ENDPOINT, 20) is True
    git(remote, "push", "-q", "origin", "--delete", ENDPOINT)
    return narrow


def held_refs(root: Path) -> list[str]:
    return git(root, "for-each-ref", "--format=%(refname)", "refs/remotes").split()


@pytest.mark.parametrize(
    "command",
    [("task", "list"), ("task", "show", "claims/01-endpoint")],
    ids=["list", "show"],
)
def test_a_narrow_clone_stops_reading_a_deleted_branch_as_a_claim(remote, command):
    narrow = holding_a_deleted_branch(remote)
    never = single_branch_clone(remote, "never")

    assert shown_json(narrow, *command) == shown_json(never, *command)
    assert f"refs/remotes/origin/{ENDPOINT}" not in held_refs(narrow)


def answering_once(narrow: Path) -> None:
    """Have the remote answer the fetch, and nothing that is asked after it."""
    program = narrow.parent / "once.sh"
    program.write_text(
        '#!/bin/sh\nmkdir "$0.asked" 2>/dev/null || exit 1\nexec git-upload-pack "$@"\n'
    )
    program.chmod(0o755)
    git(narrow, "config", "remote.origin.uploadpack", str(program))


@pytest.mark.parametrize(
    ("command", "status"),
    [
        (("task", "list"), 0),
        (("task", "start", "claims/02-panel"), 1),
    ],
    ids=["list", "start"],
)
def test_no_ref_is_removed_when_the_remote_does_not_say_what_it_has(
    remote, command, status
):
    narrow = holding_a_deleted_branch(remote)
    answering_once(narrow)

    done = run(*command, "--root", narrow)

    assert done.exit_code == status, done.output
    assert "could not fetch from the remote" in done.stderr
    assert f"refs/remotes/origin/{ENDPOINT}" in held_refs(narrow)


def shown_json(root, *command: str):
    done = run(*command, "--json", "--root", root)
    assert done.exit_code == 0, done.output
    return json.loads(done.stdout)


def states_shown(root, id: str = "claims/01-endpoint") -> dict[str, str]:
    """Give a task's state in each of the four places a state is shown."""
    intent = run("intent", "show", "claims", "--root", root).stdout.splitlines()
    row = f"task\t{id}\t"
    return {
        "intent show": next(
            line.removeprefix(row) for line in intent if line.startswith(row)
        ),
        "intent list": next(
            task["state"]
            for task in shown_json(root, "intent", "list")[0]["tasks"]
            if task["id"] == id
        ),
        "task list": next(
            task["state"]
            for task in shown_json(root, "task", "list")
            if task["id"] == id
        ),
        "task show": shown_json(root, "task", "show", id)["state"],
    }


def everywhere(state: str) -> dict[str, str]:
    return dict.fromkeys(
        ("intent show", "intent list", "task list", "task show"), state
    )


ASKED = "api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100"


# What a pull request makes of a task is decided in `domain/tasks.py`, and
# `tests/domain/test_tasks.py` checks each case. These two check the wiring:
# that every command that shows a state asks `gh`, and shows what was decided.


def test_each_place_a_state_is_shown_reads_the_open_pull_requests(remote, gh):
    # The task has no branch anywhere, so only its pull request can claim it.
    write_pulls(gh, pull_row(ENDPOINT, 7, draft=True))
    assert states_shown(remote) == everywhere("claimed")
    assert calls(gh) == [ASKED.split(" ")] * 4
    assert git(remote, "branch", "--all", "--list", "*task/*").strip() == ""

    write_pulls(gh, pull_row(ENDPOINT, 7))
    assert states_shown(remote) == everywhere("in review")

    listed = shown_json(remote, "task", "list")
    assert [(row["id"], row["state"], row["pull_request"]) for row in listed] == [
        ("claims/01-endpoint", "in review", LINK),
        ("claims/02-panel", "ready", None),
    ]
    assert shown_json(remote, "task", "show", "claims/01-endpoint")["pull_request"] == (
        LINK
    )
    shown = run("task", "show", "claims/01-endpoint", "--root", remote)
    assert f"pull-request\t{LINK}" in shown.stdout.splitlines()


def test_with_a_gh_that_fails_the_tasks_are_listed_and_none_is_in_review(remote, gh):
    git(remote, "push", "-q", "origin", f"main:{ENDPOINT}")
    write_pulls(gh, pull_row(ENDPOINT, 7))
    gh.fail.write_text("list\n")

    listed = run("task", "list", "--json", "--root", remote, "-v")

    assert listed.exit_code == 0
    rows = json.loads(listed.stdout)
    assert [(row["state"], row["pull_request"]) for row in rows] == [
        ("claimed", None),
        ("ready", None),
    ]
    assert "listed no pull requests, so no task reads as in review" in listed.stderr


def _typed(command: str) -> str:
    return json.dumps(
        {
            "hook_event_name": "UserPromptExpansion",
            "session_id": "s1",
            "command_name": command,
        }
    )


def test_typing_the_command_grants_its_session_until_it_ends(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    grant = tmp_path / "asdlc" / "grants" / "s1"

    CliRunner().invoke(cli, ["hook", "run", "grant"], input=_typed("asdlc:other"))
    assert not grant.exists()

    typed = _typed("asdlc:allow-merge")
    done = CliRunner().invoke(cli, ["hook", "run", "grant"], input=typed)
    assert (done.exit_code, done.stdout, grant.is_file()) == (0, "", True)

    ended = json.dumps({"hook_event_name": "SessionEnd", "session_id": "s1"})
    done = CliRunner().invoke(cli, ["hook", "run", "revoke"], input=ended)
    assert (done.exit_code, grant.exists()) == (0, False)


def _bash(command: str, cwd: Path, **more: str) -> str:
    return json.dumps(
        {
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "cwd": str(cwd),
            "session_id": "s1",
            **more,
        }
    )


def _merge_hook(given: str) -> str:
    done = CliRunner().invoke(cli, ["hook", "run", "merge"], input=given)
    assert done.exit_code == 0, done.output
    return done.stdout


def test_a_merge_is_refused_until_the_session_has_a_grant(
    repository, tmp_path_factory, monkeypatch
):
    data = tmp_path_factory.mktemp("data")
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    call = _bash("gh pr merge 5", repository)

    assert "/asdlc:allow-merge" in _merge_hook(call)
    assert "deny" in _merge_hook(_bash("git push", repository))

    CliRunner().invoke(cli, ["hook", "run", "grant"], input=_typed("asdlc:allow-merge"))
    assert _merge_hook(call) == ""
    assert "subagent" in _merge_hook(_bash("gh pr merge 5", repository, agent_id="a"))
    assert "deny" in _merge_hook(_bash("gh pr merge 5", repository, session_id="s2"))


def test_a_bare_push_is_refused_where_the_folder_pushes_to_main(
    remote, tmp_path_factory, monkeypatch
):
    data = tmp_path_factory.mktemp("data")
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
    git(remote, "config", "push.default", "upstream")
    git(remote, "switch", "-q", "-c", "work", "--track", "origin/main")

    assert "deny" in _merge_hook(_bash("git push", remote))


def test_nothing_is_refused_where_main_has_no_intent(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "first")

    assert _merge_hook(_bash("gh pr merge 5 && git push origin main", tmp_path)) == ""


def _write(cwd: Path, branch: str | None = "main", **more: str) -> str:
    tool_input = {"owner": "someone", "repo": "thing"}
    if branch is not None:
        tool_input["branch"] = branch
    return json.dumps(
        {
            "tool_name": "mcp__github__push_files",
            "tool_input": tool_input,
            "cwd": str(cwd),
            "session_id": "s1",
            **more,
        }
    )


def _write_hook(given: str) -> str:
    done = CliRunner().invoke(cli, ["hook", "run", "write"], input=given)
    assert done.exit_code == 0, done.output
    return done.stdout


def _denial(said: str) -> str:
    out = json.loads(said)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


@pytest.fixture
def data(tmp_path_factory, monkeypatch) -> None:
    """Give the hooks a folder of their own to keep grants in."""
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path_factory.mktemp("data")))


@pytest.mark.parametrize("branch", ["main", None])
def test_a_write_to_main_is_refused_where_the_named_repository_uses_asdlc(
    remote, gh, data, branch
):
    gh.intent.write_text('[{"name": "claims"}]')

    reason = _denial(_write_hook(_write(remote, branch)))

    assert "would move main" in reason
    assert "Ask them to type /asdlc:allow-merge" in reason
    assert "could not find out" not in reason
    assert "repos/someone/thing/contents/intent?ref=main" in calls(gh)[0]


def test_a_write_is_refused_where_the_repository_cannot_be_looked_up(remote, gh, data):
    gh.fail.write_text("intent")

    reason = _denial(_write_hook(_write(remote)))

    assert "could not find out whether the repository uses it" in reason


def test_a_write_to_main_is_let_through_where_it_has_no_intent(remote, gh, data):
    gh.main.write_text('{"name": "main"}')

    assert _write_hook(_write(remote)) == ""


def test_a_write_to_another_branch_is_not_looked_up(remote, gh, data):
    gh.intent.write_text('[{"name": "claims"}]')

    assert _write_hook(_write(remote, "work")) == ""
    assert calls(gh) == []


def test_a_grant_lets_the_main_agent_write_to_main_and_no_subagent(remote, gh, data):
    gh.intent.write_text('[{"name": "claims"}]')
    CliRunner().invoke(cli, ["hook", "run", "grant"], input=_typed("asdlc:allow-merge"))

    assert _write_hook(_write(remote)) == ""
    assert calls(gh) == []
    assert "subagent" in _denial(_write_hook(_write(remote, agent_id="a")))


def _merge_tool(cwd: Path, **more: str) -> str:
    return json.dumps(
        {
            "tool_name": "mcp__github__merge_pull_request",
            "tool_input": {"owner": "someone", "repo": "thing", "pullNumber": 5},
            "cwd": str(cwd),
            "session_id": "s1",
            **more,
        }
    )


@pytest.mark.parametrize(
    ("answer", "fail", "unknown"),
    [('[{"name": "claims"}]', None, False), (None, "intent", True)],
    ids=["uses-asdlc", "cannot-be-looked-up"],
)
def test_a_merge_is_judged_by_the_repository_the_tool_names(
    gh, data, tmp_path_factory, remote, answer, fail, unknown
):
    if answer:
        gh.intent.write_text(answer)
    if fail:
        gh.fail.write_text(fail)
    # A folder that does not use asdlc, which names the same stand-in for gh.
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    git(elsewhere, "init", "-q", "-b", "main")
    git(elsewhere, "config", "asdlc.gh", git(remote, "config", "asdlc.gh").strip())

    reason = _denial(_merge_hook(_merge_tool(elsewhere)))

    assert "merges a pull request" in reason
    assert ("could not find out" in reason) is unknown
    assert "repos/someone/thing/contents/intent?ref=main" in calls(gh)[0]


def test_a_merge_tool_is_let_through_where_neither_repository_uses_asdlc(
    gh, data, tmp_path_factory, remote
):
    gh.main.write_text('{"name": "main"}')
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    git(elsewhere, "init", "-q", "-b", "main")
    git(elsewhere, "config", "asdlc.gh", git(remote, "config", "asdlc.gh").strip())

    assert _merge_hook(_merge_tool(elsewhere)) == ""
    assert calls(gh)


def test_a_merge_tool_is_still_refused_in_a_folder_that_uses_asdlc(remote, gh, data):
    gh.main.write_text('{"name": "main"}')

    assert "merges a pull request" in _denial(_merge_hook(_merge_tool(remote)))
    assert calls(gh) == []


def test_eval_list_gives_each_case_and_says_which_file_is_not_one(repository):
    cases = repository / ".asdlc" / "evals"
    cases.mkdir(parents=True)
    (cases / "a.toml").write_text(
        'from = "0123456789"\nprompt = "Do it\\nnow"\n'
        'checks = ["true"]\nmay_change = ["a"]\n'
    )
    (cases / "b.toml").write_text("from =")

    done = run("eval", "list", "--root", repository)

    assert (done.exit_code, done.stdout) == (1, "a\t0123456\t1\tDo it\n")
    assert ".asdlc/evals/b.toml" in done.stderr


def _merged_fix(remote: Path, branch: str = "fix/a") -> None:
    """Merge a branch into main, and have `gh` answer for its pull request."""
    commit_files(remote, {".asdlc/checks": "true\n"}, "checks")
    git(remote, "push", "-q", "origin", "main")
    git(remote, "switch", "-q", "-c", branch)
    commit_files(remote, {"a.py": "x", "tests/test_a.py": "y"}, "fix")
    git(remote, "switch", "-q", "main")
    git(remote, "merge", "-q", "--no-ff", "--no-edit", branch)
    merge = git(remote, "rev-parse", "HEAD").strip()
    answer = remote.parent / "one.json"
    answer.write_text(
        f'{{"head": {{"ref": "{branch}"}}, "title": "Fix a", "body": "Because.",'
        f' "merged_at": "2026-01-01T00:00:00Z", "merge_commit_sha": "{merge}"}}'
    )
    program = remote.parent / "one-gh"
    program.write_text(f'#!/bin/sh\nexec cat "{answer}"\n')
    program.chmod(0o755)
    git(remote, "config", "asdlc.gh", str(program))


def test_eval_new_writes_a_case_from_a_merged_pull_request(remote, gh):
    _merged_fix(remote)

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)
    listed = run("eval", "list", "--root", remote)
    again = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert (done.exit_code, done.stdout) == (0, ".asdlc/evals/fix-a.toml\n")
    assert "\t1\tMake the change described below" in listed.stdout
    assert (again.exit_code, "there already" in again.stderr) == (1, True)


UNFETCHED = "could not fetch from the remote, so this is as of the last fetch"


def _case_checks(root: Path) -> list[str]:
    """Read the check lines of the case `eval new` wrote as `fix-a`."""
    return tomllib.loads((root / ".asdlc/evals/fix-a.toml").read_text())["checks"]


def _push_no_checks(remote: Path) -> str:
    """Remove `.asdlc/checks` from main, push that, and return the commit."""
    git(remote, "rm", "-q", ".asdlc/checks")
    git(remote, "commit", "-q", "-m", "no checks")
    git(remote, "push", "-q", "origin", "main")
    return git(remote, "rev-parse", "HEAD").strip()


@pytest.mark.parametrize("checks_before", ["none", "old"])
def test_eval_new_fetches_before_it_reads_the_checks(remote, gh, checks_before):
    if checks_before == "none":
        stale = _push_no_checks(remote)
    else:
        stale = git(remote, "rev-parse", "HEAD").strip()
    _merged_fix(remote)
    git(remote, "update-ref", "refs/remotes/origin/main", stale)

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert done.exit_code == 0, done.output
    assert _case_checks(remote) == ["true"]


def test_eval_new_with_no_remote_reads_the_local_main_and_does_not_warn(remote, gh):
    _merged_fix(remote)
    git(remote, "remote", "remove", "origin")

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert done.exit_code == 0, done.output
    assert _case_checks(remote) == ["true"]
    assert "could not fetch from the remote" not in done.stderr


def test_eval_new_goes_on_with_what_was_last_fetched_when_the_fetch_fails(remote, gh):
    _merged_fix(remote)
    git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert done.exit_code == 0, done.output
    assert _case_checks(remote) == ["true"]
    assert UNFETCHED in done.stderr


def test_eval_new_still_refuses_when_the_fetch_fails_with_no_checks(remote, gh):
    _push_no_checks(remote)
    git(remote, "remote", "set-url", "origin", str(remote.parent / "gone.git"))

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert done.exit_code == 1
    assert "main has no .asdlc/checks" in done.stderr
    assert UNFETCHED in done.stderr
    assert not (remote / ".asdlc/evals/fix-a.toml").exists()


def test_eval_new_prints_the_path_as_json(remote, gh):
    _merged_fix(remote)

    done = run("eval", "new", "fix-a", "--pr", 7, "--json", "--root", remote)

    assert done.exit_code == 0, done.output
    assert json.loads(done.stdout) == ".asdlc/evals/fix-a.toml"


def test_eval_new_prints_the_plain_path_when_quiet(remote, gh):
    _merged_fix(remote)

    done = run("eval", "new", "fix-a", "--pr", 7, "-q", "--root", remote)

    assert (done.exit_code, done.stdout) == (0, ".asdlc/evals/fix-a.toml\n")


def test_eval_new_starts_a_case_where_the_branch_last_took_main_in(remote, gh):
    commit_files(remote, {".asdlc/checks": "true\n"}, "checks")
    git(remote, "push", "-q", "origin", "main")
    git(remote, "switch", "-q", "-c", "fix/a")
    commit_files(remote, {"a.py": "x"}, "fix")
    git(remote, "switch", "-q", "main")
    commit_files(remote, {"tests/test_needed.py": "n"}, "needed")
    taken = git(remote, "rev-parse", "HEAD").strip()
    git(remote, "switch", "-q", "fix/a")
    git(remote, "merge", "-q", "--no-ff", "--no-edit", "main")
    commit_files(remote, {"tests/test_a.py": "y"}, "test the fix")
    tip = git(remote, "rev-parse", "HEAD").strip()
    git(remote, "switch", "-q", "main")
    commit_files(remote, {"tests/test_later.py": "z"}, "later")
    git(remote, "merge", "-q", "--no-ff", "--no-edit", "fix/a")
    merge = git(remote, "rev-parse", "HEAD").strip()
    answer = remote.parent / "one.json"
    answer.write_text(
        '{"head": {"ref": "fix/a"}, "title": "Fix a", "body": "Because.",'
        f' "merged_at": "2026-01-01T00:00:00Z", "merge_commit_sha": "{merge}"}}'
    )
    program = remote.parent / "one-gh"
    program.write_text(f'#!/bin/sh\nexec cat "{answer}"\n')
    program.chmod(0o755)
    git(remote, "config", "asdlc.gh", str(program))

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    assert done.exit_code == 0, done.output
    case = tomllib.loads((remote / ".asdlc/evals/fix-a.toml").read_text())
    differs = git(remote, "diff", "--no-renames", "--name-only", taken, f"{merge}^2")
    assert (case["from"], case["graded_at"]) == (taken, tip)
    assert case["may_change"] == differs.split()
    assert case["grading"] == ["tests/test_a.py"]


def test_measure_list_gives_a_line_for_every_indicator(repository):
    done = run("measure", "list", "--root", repository)

    lines = done.stdout.splitlines()
    assert (done.exit_code, len(lines)) == (0, 32)
    assert all(line.count("\t") == 6 for line in lines)
    assert any(line.startswith("dora\tdeploy\tlagging\t-\t0\t") for line in lines)


def _github_with_check_runs(remote: Path, total: int, given: int) -> None:
    """Stand in for `gh`: one closed task pull request, and its commit's runs.

    All `given` runs pass but the one after the first 100, and each page says
    there are `total`. As `gh` does, a later page is printed only when
    `--paginate` is asked for.
    """
    folder = remote.parent / "history"
    folder.mkdir()
    runs = [
        {
            "id": n,
            "name": f"check-{n}",
            "conclusion": "failure" if n == 100 else "success",
            "started_at": "2026-01-01T00:00:00Z",
            "check_suite": {"id": 9},
        }
        for n in range(given)
    ]
    answers = {
        "pulls": [
            {
                "number": 7,
                "head": {"ref": "task/claims/01-endpoint", "sha": "s1"},
                "base": {"ref": "main"},
                "user": {"login": "ann"},
                "created_at": "2026-01-01T01:00:00Z",
                "merged_at": "2026-01-01T02:00:00Z",
                "merge_commit_sha": "abc",
                "draft": False,
            }
        ],
        "timeline": [
            {
                "event": "committed",
                "sha": "s1",
                "parents": [{}],
                "committer": {"date": "2026-01-01T00:00:00Z"},
            }
        ],
        "first": {"total_count": total, "check_runs": runs[:100]},
        "later": {"total_count": total, "check_runs": runs[100:]},
    }
    for name, answer in answers.items():
        (folder / name).write_text(json.dumps(answer))
    program = folder / "gh"
    program.write_text(
        "#!/bin/sh\n"
        "paginate=\n"
        'for last; do [ "$last" = --paginate ] && paginate=1; done\n'
        'case "$last" in\n'
        f'  *check-runs*) cat "{folder}/first"\n'
        f'    [ -z "$paginate" ] || cat "{folder}/later" ;;\n'
        f'  *timeline*) cat "{folder}/timeline" ;;\n'
        f'  *state=closed*) cat "{folder}/pulls" ;;\n'
        "  *) exit 1 ;;\n"
        "esac\n"
    )
    program.chmod(0o755)
    git(remote, "config", "asdlc.gh", str(program))


def _first_pass_ci(remote: Path):
    """Give what `measure list` says of it, and what `measure show -v` does."""
    listed = run("measure", "list", "--root", remote)
    shown = run("measure", "show", "first-pass-ci", "-v", "--root", remote)
    assert (listed.exit_code, shown.exit_code) == (0, 0)
    [row] = [
        fields
        for fields in (line.split("\t") for line in listed.stdout.splitlines())
        if "first-pass-ci" in fields
    ]
    return row, shown


def test_a_failed_check_run_after_the_first_100_fails_first_pass_ci(remote):
    _github_with_check_runs(remote, total=120, given=120)

    row, shown = _first_pass_ci(remote)

    assert row[3:5] == ["0%", "1"]
    assert [line.split("\t")[1] for line in shown.stdout.splitlines()] == ["0%"]


def test_first_pass_ci_has_no_number_when_check_runs_are_missing(remote):
    _github_with_check_runs(remote, total=120, given=100)

    row, shown = _first_pass_ci(remote)

    assert row[3:6] == ["-", "0", "GitHub did not answer"]
    assert shown.stdout == ""
    assert "GitHub did not answer" in shown.stderr


def test_measure_list_since_a_date_runs_the_period_until_now(remote):
    _github_with_check_runs(remote, total=1, given=1)

    listed = run(
        *("measure", "list", "--since", "2025-01-01", "--json", "--root", remote)
    )

    rows = json.loads(listed.stdout)
    (row,) = [row for row in rows if row["name"] == "merged-per-week"]
    assert 0 < row["value"] < 1


def test_measure_counts_a_merge_into_another_branch_only_when_main_holds_it(remote):
    program = remote.parent / "gh-stacked"
    pulls = [
        {
            "number": number,
            "head": {"ref": f"task/claims/{number:02}-x", "sha": sha},
            "base": {"ref": "stack"},
            "user": {"login": "ann"},
            "created_at": "2026-01-01T01:00:00Z",
            "merged_at": "2026-01-01T02:00:00Z",
            "merge_commit_sha": "0" * 40,
            "draft": False,
        }
        for number, sha in (
            (1, git(remote, "rev-parse", "HEAD").strip()),
            (2, "1" * 40),
        )
    ]
    (remote.parent / "stacked.json").write_text(json.dumps(pulls))
    program.write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *timeline*) echo '[]' ;;\n"
        f'  *state=closed*) cat "{remote.parent}/stacked.json" ;;\n'
        "  *) exit 1 ;;\n"
        "esac\n"
    )
    program.chmod(0o755)
    git(remote, "config", "asdlc.gh", str(program))

    shown = run("measure", "show", "merged-per-week", "--root", remote)

    assert shown.exit_code == 0
    assert [line.split("\t")[0] for line in shown.stdout.splitlines()] == [
        "#1 task/claims/01-x"
    ]


def test_measure_list_outside_a_repository_is_status_4(tmp_path):
    assert run("measure", "list", "--root", tmp_path).exit_code == 4


def test_measure_show_prints_the_changes_behind_a_value_and_since_limits_them(
    repository,
):
    commit_files(repository, {"CLAUDE.md": "x"}, "note it")

    shown = run("measure", "show", "repeated-mistakes", "--root", repository)
    none = run(
        *("measure", "show", "repeated-mistakes", "--root", repository),
        *("--since", "2999-01-01"),
    )

    assert (shown.exit_code, len(shown.stdout.splitlines())) == (0, 1)
    assert (none.exit_code, none.stdout) == (0, "")


def test_measure_in_a_shallow_clone_gives_no_value_that_needs_the_history(
    repository, tmp_path_factory
):
    clone = tmp_path_factory.mktemp("shallow") / "clone"
    git(repository, "clone", "-q", "--depth", "1", repository.as_uri(), str(clone))
    # With no `origin`, no `gh` is asked.
    git(clone, "remote", "remove", "origin")
    needing = {
        "time-to-intent",
        "intent-churn",
        "intent-to-spec",
        "spec-rework",
        "diff-matches-plan",
        "repeated-mistakes",
    }

    for since in ((), ("--since", "2000-01-01")):
        done = run("measure", "list", *since, "--json", "--root", clone)
        rows = [r for r in json.loads(done.stdout) if r["name"] in needing]

        assert done.exit_code == 0
        assert [(r["value"], r["count"], r["note"]) for r in rows] == [
            (None, 0, "the clone is shallow")
        ] * 6

    shown = run("measure", "show", "repeated-mistakes", "--root", clone)

    assert (shown.exit_code, shown.stdout) == (0, "")
    assert shown.stderr == (
        "Warning: repeated-mistakes has no value: the clone is shallow\n"
    )

    # A reason other than the clone is still said only with `-v`.
    quiet = run("measure", "show", "first-pass-merges", "--root", clone)
    told = run("measure", "show", "first-pass-merges", "-v", "--root", clone)

    assert (quiet.exit_code, quiet.stdout, quiet.stderr) == (0, "", "")
    assert "first-pass-merges has no value: " in told.stderr
    assert "shallow" not in told.stderr


def test_measure_show_of_an_unknown_name_is_status_3(repository):
    done = run("measure", "show", "speed", "--root", repository)

    assert done.exit_code == 3


def declare(root: Path, *rows: str) -> None:
    listed = root / ".asdlc" / "policies.md"
    listed.parent.mkdir(exist_ok=True)
    table = ("| Skill | Owner | Retired |", "|---|---|---|", *rows)
    listed.write_text("\n".join(table) + "\n")


def test_policy_list_is_what_is_in_use_in_the_files_order(tmp_path):
    declare(
        tmp_path,
        "| pii-in-logs | Security team | |",
        "| old-rule | Security team | yes |",
        "| authoring:skills | Bruk Habtu | |",
    )
    listed = run("policy", "list", "--root", tmp_path)
    assert listed.exit_code == 0
    assert listed.stdout == "pii-in-logs\tSecurity team\nauthoring:skills\tBruk Habtu\n"
    quiet = run("policy", "list", "-q", "--root", tmp_path)
    assert quiet.stdout == "pii-in-logs\nauthoring:skills\n"
    as_json = run("policy", "list", "--json", "--root", tmp_path)
    assert json.loads(as_json.stdout) == [
        {"name": "pii-in-logs", "owner": "Security team"},
        {"name": "authoring:skills", "owner": "Bruk Habtu"},
    ]


@pytest.mark.parametrize(
    "rows",
    [None, (), ("| old-rule | Security team | yes |",)],
    ids=["no file", "no rows", "all retired"],
)
def test_policy_list_prints_nothing_with_none_in_use(tmp_path, rows):
    if rows is not None:
        declare(tmp_path, *rows)
    listed = run("policy", "list", "--root", tmp_path)
    assert (listed.exit_code, listed.stdout) == (0, "")
    as_json = run("policy", "list", "--json", "--root", tmp_path)
    assert (as_json.exit_code, as_json.stdout) == (0, "[]\n")


def test_policy_list_says_why_a_list_cannot_be_read(tmp_path):
    declare(tmp_path, "| pii-in-logs | | |")
    listed = run("policy", "list", "--json", "--root", tmp_path)
    assert (listed.exit_code, listed.stdout) == (1, "")
    assert ".asdlc/policies.md" in listed.stderr
    assert "has no owner" in listed.stderr


@pytest.mark.parametrize("target", [(), ("claims",)], ids=["all", "one intent"])
def test_document_check_reports_a_policy_list_that_cannot_be_read(repository, target):
    declare(repository, "| pii-in-logs | | |")
    done = run("document", "check", *target, "--root", repository)
    assert done.exit_code == 1
    path, rule, _ = done.stdout.strip().split("\t")
    assert (path, rule) == (".asdlc/policies.md", "policy-list")


def applied(repository: Path, name: str) -> Path:
    spec = repository / "intent" / "claims" / "spec.md"
    spec.write_text(f"---\nkind: spec\npolicies: [{name}]\n---\n")
    return spec


def test_document_check_and_the_lint_hook_find_an_undeclared_policy(repository):
    spec = applied(repository, "nobody")
    done = run("document", "check", "--root", repository)
    assert done.exit_code == 1
    path, rule, _ = done.stdout.strip().split("\t")
    assert (path, rule) == ("intent/claims/spec.md", "policy")
    context = lint_hook(repository, spec)["hookSpecificOutput"]["additionalContext"]
    assert "intent/claims/spec.md: [policy]" in context


def test_document_check_of_one_intent_reports_a_policy_with_no_skill(repository):
    declare(repository, "| pii-in-logs | Security team | |")
    spec = applied(repository, "pii-in-logs")
    done = run("document", "check", "claims", "--root", repository)
    assert done.exit_code == 1
    path, rule, _ = done.stdout.strip().split("\t")
    assert (path, rule) == (".asdlc/policies.md", "policy-skill")
    context = lint_hook(repository, spec)["hookSpecificOutput"]["additionalContext"]
    assert ".asdlc/policies.md: [policy-skill]" in context
    skill = repository / ".claude" / "skills" / "pii-in-logs" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("")
    assert run("document", "check", "claims", "--root", repository).stdout == ""


def a_spec(repository: Path, content: bytes = b"---\nkind: spec\n---\n") -> Path:
    declare(
        repository,
        "| pii-in-logs | Security team | |",
        "| authoring:skills | Bruk Habtu | |",
    )
    spec = repository / "intent" / "claims" / "spec.md"
    spec.write_bytes(content)
    return spec


def spec_set(repository: Path, *args: str):
    return run("spec", "set", "claims", *args, "--root", repository)


def test_spec_set_writes_the_names_in_order_and_prints_the_path(repository):
    spec = a_spec(repository, b"---\r\nkind: spec\r\n---\r\n# Spec\r\n")
    done = spec_set(
        repository,
        *("--policy", "authoring:skills"),
        *("--policy", "pii-in-logs"),
        *("--policy", "authoring:skills"),
    )
    assert (done.exit_code, done.stdout) == (0, "intent/claims/spec.md\n")
    assert spec.read_bytes() == (
        b"---\r\nkind: spec\r\npolicies: [authoring:skills, pii-in-logs]\r\n"
        b"---\r\n# Spec\r\n"
    )

    none = spec_set(repository)
    assert none.exit_code == 0
    assert spec.read_bytes() == (
        b"---\r\nkind: spec\r\npolicies: []\r\n---\r\n# Spec\r\n"
    )


def test_spec_set_refused_leaves_the_file_and_is_status_1(repository):
    spec = a_spec(repository)
    before = spec.read_bytes()
    done = spec_set(repository, "--policy", "nothing")
    assert (done.exit_code, done.stdout) == (1, "")
    assert "not a policy in use" in done.stderr
    assert spec.read_bytes() == before


def test_spec_set_with_no_spec_is_status_3_and_writes_none(repository):
    done = spec_set(repository)
    assert (done.exit_code, done.stdout) == (3, "")
    assert not (repository / "intent" / "claims" / "spec.md").exists()


def test_spec_set_refuses_a_spec_on_main(repository):
    spec = a_spec(repository)
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "spec")
    before = spec.read_bytes()
    done = spec_set(repository, "--policy", "pii-in-logs")
    assert (done.exit_code, "is on main" in done.stderr) == (1, True)
    assert spec.read_bytes() == before


def test_spec_set_with_no_main_is_status_4_and_leaves_the_file(tmp_path):
    spec = tmp_path / "intent" / "claims" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text("---\nkind: spec\n---\n")
    done = spec_set(tmp_path)
    assert done.exit_code == 4
    assert spec.read_text() == "---\nkind: spec\n---\n"


SPEC = "intent/claims/spec.md"


@pytest.mark.parametrize("make", [not_utf8, dangling, folder])
def test_document_check_reports_what_it_cannot_read_beside_a_fault(tmp_path, make):
    make(tmp_path / SPEC)
    (tmp_path / "intent" / "claims" / "plan.md").write_text("---\nkind: task\n---\n")

    done = run("document", "check", "--root", tmp_path)

    assert done.exit_code == 1, done.output
    assert f"{SPEC}\tunreadable\tcannot be read: " in done.stdout
    assert "intent/claims/plan.md\tkind\t" in done.stdout
    assert done.stderr == ""


def test_document_check_of_an_intent_with_nothing_readable_reports_it(tmp_path):
    not_utf8(tmp_path / "intent" / "lone" / "intent.md")

    done = run("document", "check", "lone", "--root", tmp_path)

    assert done.exit_code == 1, done.output
    assert done.stdout.startswith("intent/lone/intent.md\tunreadable\t")


def test_document_check_passes_over_a_dangling_lock_file(example, tmp_path):
    shutil.copytree(example, tmp_path, dirs_exist_ok=True)
    dangling(tmp_path / "intent" / "claims-status" / ".#intent.md")

    done = run("document", "check", "--root", tmp_path)

    assert (done.exit_code, done.output) == (0, "")


def test_requirement_list_names_what_it_cannot_read_on_stderr(tmp_path):
    not_utf8(tmp_path / SPEC)

    done = run("requirement", "list", "--root", tmp_path)

    assert (done.exit_code, done.stdout) == (0, ""), done.output
    assert f"Warning: {SPEC} cannot be read: it is not UTF-8 text\n" in done.stderr


@pytest.mark.parametrize("words", [["list"], ["show", "refunds.R1"]])
def test_a_requirement_command_names_what_it_cannot_read_on_main(repository, words):
    spec = "---\nkind: spec\n---\n# Spec: refunds\n### R1: money goes back\n"
    commit_files(repository, {"intent/refunds/spec.md": spec}, "refunds spec")
    not_utf8(repository / SPEC)
    git(repository, "add", SPEC)
    git(repository, "commit", "-q", "-m", "a spec that cannot be read")
    (repository / SPEC).unlink()

    done = run("requirement", *words, "--root", repository)

    assert done.exit_code == 0, done.output
    assert "refunds.R1" in done.stdout
    warned = f"Warning: {SPEC} at main cannot be read: it is not UTF-8 text\n"
    assert warned in done.stderr


def test_spec_new_names_what_it_cannot_read_and_writes_the_spec(repository):
    other = "intent/other/intent.md"
    not_utf8(repository / other)

    done = run("spec", "new", "claims", "--root", repository)

    assert (done.exit_code, done.stdout) == (0, f"{SPEC}\n"), done.output
    assert done.stderr.count(f"Warning: {other} cannot be read") == 1


def test_the_lint_hook_names_what_it_cannot_read(repository):
    not_utf8(repository / SPEC)
    intent = repository / "intent" / "claims" / "intent.md"

    context = lint_hook(repository, intent)["hookSpecificOutput"]["additionalContext"]

    assert f"{SPEC}: [unreadable]" in context


ACTS = [
    ("intent", "close", "claims"),
    ("task", "new", "claims/03-more", "--step", "1", "--size", "2"),
]


@pytest.mark.parametrize("command", ACTS, ids=["intent close", "task new"])
def test_acting_on_an_intent_with_an_unreadable_document_refuses(remote, command):
    # The plan, so that `task new` has no step to find either.
    plan = "intent/claims/plan.md"
    (remote / plan).unlink()
    not_utf8(remote / plan)
    before = refs_and_changes(remote)

    done = run(*command, "--root", remote)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert f"while these cannot be read: {plan}" in done.stderr
    assert done.stderr.count(f"Warning: {plan} cannot be read") == 1
    assert refs_and_changes(remote) == before


@pytest.mark.parametrize("command", ACTS, ids=["intent close", "task new"])
def test_a_broken_file_of_another_intent_does_not_refuse(remote, command):
    other = "intent/other/intent.md"
    not_utf8(remote / other)

    done = run(*command, "--root", remote)

    assert done.exit_code == 0, done.output
    assert f"Warning: {other} cannot be read" in done.stderr


def undecodable_list(root: Path) -> None:
    declare(root)
    listed = root / ".asdlc" / "policies.md"
    listed.write_bytes(listed.read_bytes() + b"\xff\n")


def test_policy_list_reports_a_list_that_is_not_utf8(tmp_path):
    undecodable_list(tmp_path)
    done = run("policy", "list", "--root", tmp_path)
    ran_without_traceback(done)
    assert (done.exit_code, done.stdout) == (1, "")
    assert ".asdlc/policies.md" in done.stderr


@pytest.mark.parametrize("target", [(), ("claims",)], ids=["all", "one intent"])
def test_document_check_reports_a_policy_list_that_is_not_utf8(repository, target):
    undecodable_list(repository)
    done = run("document", "check", *target, "--root", repository)
    ran_without_traceback(done)
    assert done.exit_code == 1
    path, rule, _ = done.stdout.strip().split("\t")
    assert (path, rule) == (".asdlc/policies.md", "policy-list")


def test_spec_set_refuses_a_policy_list_that_is_not_utf8(repository):
    spec = a_spec(repository)
    undecodable_list(repository)
    before = spec.read_bytes()
    done = spec_set(repository, "--policy", "pii-in-logs")
    ran_without_traceback(done)
    assert (done.exit_code, done.stdout) == (1, "")
    assert ".asdlc/policies.md" in done.stderr
    assert spec.read_bytes() == before


def test_the_lint_hook_names_a_policy_list_that_is_not_utf8(repository):
    undecodable_list(repository)
    payload = {
        "tool_name": "Write",
        "cwd": str(repository),
        "tool_input": {
            "file_path": str(repository / "intent" / "claims" / "intent.md")
        },
    }
    done = run("hook", "run", "lint", input=json.dumps(payload))
    ran_without_traceback(done)
    assert done.exit_code == 0
    context = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]
    assert ".asdlc/policies.md: [policy-list]" in context


def test_spec_set_refuses_a_spec_that_is_not_utf8(repository):
    spec = a_spec(repository, b"---\nkind: spec\n---\n# Spec \xff\n")
    before = spec.read_bytes()
    done = spec_set(repository, "--policy", "pii-in-logs")
    ran_without_traceback(done)
    assert (done.exit_code, done.stdout) == (1, "")
    assert "intent/claims/spec.md" in done.stderr
    assert spec.read_bytes() == before


def test_task_list_names_what_it_cannot_read_on_main_and_at_which_ref(remote):
    spec = "intent/claims/spec.md"
    not_utf8(remote / spec)
    git(remote, "commit", "-q", "-a", "-m", "a spec that is not UTF-8")
    git(remote, "push", "-q", "origin", "main")

    done = run("task", "list", "--root", remote)

    ran_without_traceback(done)
    assert done.exit_code == 0, done.output
    assert "claims/01-endpoint\t" in done.stdout
    assert f"Warning: {spec} at origin/main cannot be read" in done.stderr


# A document of an intent that no command below acts on.
OTHER = "intent/other/spec.md"
READS = [
    ("requirement", "list"),
    ("requirement", "show", "claims.R1"),
    ("intent", "list"),
    ("intent", "show", "claims"),
    ("task", "list"),
    ("task", "show", "claims/01-endpoint"),
]


@pytest.mark.parametrize("make", UNREADABLE)
@pytest.mark.parametrize("command", READS, ids=" ".join)
def test_a_command_that_reads_the_files_names_what_it_cannot_read(
    tmp_path, command, make
):
    # No repository, so `task list` and `task show` read the files too.
    for relative, content in ACCEPTED.items():
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text(content)
    make(tmp_path / OTHER)

    done = run(*command, "--root", tmp_path)

    ran_without_traceback(done)
    assert done.exit_code == 0, done.output
    assert f"Warning: {OTHER} cannot be read" in done.stderr


@pytest.mark.parametrize("make", UNREADABLE)
def test_the_lint_hook_names_each_thing_it_cannot_read(repository, make):
    make(repository / SPEC)
    intent = repository / "intent" / "claims" / "intent.md"

    context = lint_hook(repository, intent)["hookSpecificOutput"]["additionalContext"]

    assert f"{SPEC}: [unreadable]" in context


WRITES = [
    ("task", "new", "claims/03-more", "--step", "1", "--size", "2"),
    ("intent", "close", "claims"),
]


@pytest.mark.parametrize("make", UNREADABLE)
@pytest.mark.parametrize("command", WRITES, ids=["task new", "intent close"])
def test_a_command_that_writes_names_what_it_cannot_read(remote, command, make):
    make(remote / OTHER)

    done = run(*command, "--root", remote)

    ran_without_traceback(done)
    assert done.exit_code == 0, done.output
    assert f"Warning: {OTHER} cannot be read" in done.stderr


@pytest.mark.parametrize("make", UNREADABLE)
@pytest.mark.parametrize("noun", ["spec", "plan"])
def test_a_new_that_looks_up_the_title_names_what_it_cannot_read(
    repository, noun, make
):
    if noun == "plan":
        commit_files(repository, {SPEC: ACCEPTED[SPEC]}, "spec")
    make(repository / OTHER)

    done = run(noun, "new", "claims", "--root", repository)

    ran_without_traceback(done)
    assert done.exit_code == 0, done.output
    assert f"Warning: {OTHER} cannot be read" in done.stderr


@pytest.mark.parametrize("make", UNREADABLE)
def test_intent_new_on_an_intent_it_cannot_read_raises_nothing(repository, make):
    entry = repository / "intent" / "slow-claims" / "intent.md"
    make(entry)
    root = known_to_git(repository)

    done = run("intent", "new", "slow-claims", "--author", "Dana", "--root", root)

    ran_without_traceback(done)
    # A dangling link is no file, so the intent is written through it.
    if make is dangling:
        assert done.exit_code == 0, done.output
    else:
        assert done.exit_code == 1, done.output
        assert "already exists" in done.stderr


def test_eval_new_names_a_task_at_the_start_that_is_not_utf8(remote, gh):
    task = "intent/claims/tasks/01-endpoint/task.md"
    not_utf8(remote / task)
    git(remote, "commit", "-q", "-a", "-m", "a task that is not UTF-8")
    _merged_fix(remote, "task/claims/01-endpoint")
    start = git(remote, "rev-parse", "HEAD^1").strip()

    done = run("eval", "new", "fix-a", "--pr", 7, "--root", remote)

    ran_without_traceback(done)
    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert f"{task} at {start[:7]} is not UTF-8 text" in done.stderr
    assert not (remote / ".asdlc" / "evals" / "fix-a.toml").exists()


# Each command that makes a document, and the branch it gets onto.
NEW_ON_A_BRANCH = {
    "intent new": (("intent", "new", "slower"), "intent/slower"),
    "intent close": (("intent", "close", "claims"), "close/claims"),
    "spec new": (("spec", "new", "claims"), "spec/claims"),
    "plan new": (("plan", "new", "claims"), "plan/claims"),
    "task new": (("task", "new", "claims/09-more", "--step", "1"), "tasks/claims"),
}


@pytest.mark.parametrize("there", [False, True], ids=["no branch", "branch there"])
@pytest.mark.parametrize("name", NEW_ON_A_BRANCH)
def test_a_new_refuses_when_git_cannot_create_a_file(
    remote, gh, unwritable, name: str, there: bool
):
    command, branch = NEW_ON_A_BRANCH[name]
    known_to_git(remote)
    unwritable()
    git(remote, "fetch", "-q", "origin")
    if there:
        git(remote, "branch", "--no-track", branch, "origin/main")
    before = refs_and_changes(remote)

    done = run(*command, "--root", remote)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert f"git could not create a file as it switched to '{branch}'" in done.stderr
    assert "unable to create file api/caf\ufffd.py" in done.stderr
    assert refs_and_changes(remote) == before


def test_branch_new_still_fails_on_gits_message_that_is_not_utf8(remote, unwritable):
    known_to_git(remote)
    unwritable()
    git(remote, "fetch", "-q", "origin")

    done = run("branch", "new", "intent/slower", "--root", remote)

    assert (done.exit_code, done.stdout) == (1, ""), done.output
    assert isinstance(done.exception, UnicodeDecodeError)


def test_with_no_origin_a_measure_from_pull_requests_says_so(repository):
    commit_files(repository, {"a.txt": "a\n"}, "work")

    listed = run("measure", "list", "--root", repository)

    rows = [line.split("\t") for line in listed.stdout.splitlines()]
    [row] = [fields for fields in rows if fields[0] == "merged-per-week"]
    assert row[3:6] == ["-", "0", "there is no GitHub remote named origin"]


def test_with_an_origin_gh_does_not_know_a_measure_says_the_same(remote, tmp_path):
    program = tmp_path / "unknown-host-gh"
    program.write_text(
        "#!/bin/sh\necho 'none of the git remotes configured for this repository "
        "point to a known GitHub host.' >&2\nexit 1\n"
    )
    program.chmod(0o755)
    git(remote, "config", "asdlc.gh", str(program))

    listed = run("measure", "list", "--root", remote)

    rows = [line.split("\t") for line in listed.stdout.splitlines()]
    [row] = [fields for fields in rows if fields[0] == "merged-per-week"]
    assert row[3:6] == ["-", "0", "there is no GitHub remote named origin"]
