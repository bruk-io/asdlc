"""Eval cases: written, read back, and drafted from a merged pull request."""

import json

import pytest

from asdlc.domain.evals import (
    Case,
    Merged,
    Outcome,
    Result,
    Run,
    Span,
    command,
    counted,
    current,
    drafted,
    ended,
    environment,
    installed_plugin,
    interrupted,
    isolation_problem,
    outside,
    rate,
    read,
    recorded,
    run_limit,
    runs,
    settings_problem,
    span,
    suites,
    written,
)

CASE = Case(
    "panel",
    'Build it.\n\n"""quoted""" and a \\ backslash\twith a tab\r\nend"',
    "abc123",
    ('just check "all"', "python -c 'print(1)'"),
    ("src/a.py", "tests/test_a.py"),
    "def456",
    ("tests/test_a.py",),
    ("uv run pytest",),
)


@pytest.mark.parametrize(
    "prompt", [CASE.prompt, "one line", "\nstarts and ends\n", 'ends in a quote"\n"']
)
def test_a_written_case_reads_back_the_same(prompt):
    case = Case(*(("panel", prompt) + (CASE.start, CASE.checks, CASE.may_change)))

    assert read("panel", written(case)) == case


def test_a_case_with_grading_files_reads_back_the_same():
    assert read("panel", written(CASE)) == CASE


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("from =", "it is not TOML"),
        ('prompt = "x"', "it has no `from`"),
        ('from = "a"\nprompt = "x"\nmay_change = ["a"]', "it has no `checks`"),
        ('from = "a"\nprompt = "x"\nchecks = "just"', "`checks` is not a list"),
        (
            'from = "a"\nprompt = "x"\nchecks = ["t"]\nmay_change = ["a"]\n'
            'grading = ["t.py"]',
            "no `graded_at` commit",
        ),
    ],
)
def test_a_file_that_is_not_a_case_says_why(text, problem):
    assert problem in read("x", text)


def merged(task: str | None = None, branch: str = "fix/a") -> Merged:
    changed = (
        ("M", "src/a.py"),
        ("A", "tests/test_a.py"),
        ("D", "tests/test_old.py"),
        ("M", "web/button.test.ts"),
    )
    return Merged(7, branch, "Fix a", "Because.", "s", "m", changed, task)


@pytest.mark.parametrize("bases", [("b1",), ("b1", "b2")])
@pytest.mark.parametrize(
    "merged_parents",
    [(), ("own", "stacked-on")],
    ids=["no merge commit", "merged only another branch"],
)
def test_a_branch_not_given_main_starts_where_it_left_it(merged_parents, bases):
    found = span("left", "m", "tip", bases, merged_parents, ("main1", "main2"))

    assert found == Span("left", "m^1", "m")


def test_a_branch_given_main_starts_at_the_one_best_common_commit():
    found = span("left", "m", "tip", ("main2",), ("own", "main2"), ("main2", "main1"))

    assert found == Span("main2", "main2", "tip")


def test_a_branch_given_main_with_two_best_common_commits_is_refused():
    found = span("left", "m", "tip", ("b1", "b2"), ("own", "main1"), ("main1",))

    assert isinstance(found, str)
    assert "b1, b2" in found


def test_a_case_from_a_pull_request_grades_with_the_tests_it_added_or_changed():
    case = drafted("a", merged(), ["just check"])

    assert case.prompt.endswith("It is not made yet.\n\nFix a\n\nBecause.")
    assert (case.start, case.graded_at) == ("s", "m")
    assert case.may_change == (
        "src/a.py",
        "tests/test_a.py",
        "tests/test_old.py",
        "web/button.test.ts",
    )
    assert case.grading == ("tests/test_a.py", "web/button.test.ts")


def test_a_tasks_case_is_prompted_with_the_task():
    case = drafted("a", merged("# Task: Do it", "task/claims/01-x"), ["just check"])

    assert case.prompt.startswith("Build the task claims/01-x.")
    assert case.prompt.endswith("# Task: Do it")


def test_a_run_gets_no_variable_a_shell_exported():
    env = environment({"HOME": "/h", "PATH": "/p", "API_TOKEN": "secret"})

    assert env == {"HOME": "/h", "PATH": "/p", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def test_a_run_is_limited_to_its_folder_its_checks_and_what_the_case_allows():
    given = command("claude", CASE, "/plugin", 3.5, "haiku")
    flags = " ".join(given)

    assert "--setting-sources project --strict-mcp-config" in flags
    assert "--permission-mode default" in flags
    assert "--max-budget-usd 3.50" in flags
    assert "Edit(./.claude/**)" in given
    assert "Bash(uv run pytest:*)" in given
    assert given[-2:] == ["--model", "haiku"]


@pytest.mark.parametrize("ceiling", [0, 1.4, 1.5, 5, 15, 40])
def test_the_limits_given_never_add_up_past_the_ceiling_less_the_reserve(ceiling):
    spent = 0.0
    while (limit := run_limit(spent, ceiling)) is not None:
        assert limit <= 4
        spent += limit

    assert spent <= max(ceiling - 1, 0)


@pytest.mark.parametrize(
    ("settings", "widens"),
    [
        (None, False),
        ({"permissions": {"deny": ["x"]}, "hooks": {}}, False),
        ({"permissions": {"allow": ["Bash(*)"]}}, True),
        ({"permissions": {"defaultMode": "bypassPermissions"}}, True),
        ({"permissions": {"additionalDirectories": ["/"]}}, True),
        ({"env": {"A": "b"}}, True),
        ("not json {", True),
    ],
)
def test_settings_that_would_widen_a_run_are_a_reason_not_to_start(settings, widens):
    text = settings if settings is None or isinstance(settings, str) else None
    if isinstance(settings, dict):
        text = json.dumps(settings)

    assert (settings_problem(text) is not None) == widens


def init(**changes) -> str:
    said = {"permissionMode": "default", "mcp_servers": [], "tools": ["Bash"]}
    return json.dumps({"type": "system", "subtype": "init"} | said | changes)


@pytest.mark.parametrize(
    ("line", "isolated"),
    [
        (init(), True),
        ("a warning on stderr", True),
        (init(permissionMode="acceptEdits"), False),
        (init(mcp_servers=[{"name": "x"}]), False),
        (init(tools=["Bash", "SendMessage"]), False),
    ],
)
def test_what_a_run_says_of_itself_must_show_it_is_isolated(line, isolated):
    assert (isolation_problem(line) is None) == isolated


def test_a_runs_cost_and_end_are_read_from_its_result():
    result = json.dumps(
        {"type": "result", "total_cost_usd": 0.5, "is_error": True, "subtype": "max"}
    )

    how = ended([init(), result])

    assert (how.started, how.cost, how.error) == (True, 0.5, "max")
    assert ended([]).cost is None


def test_a_change_is_outside_unless_a_pattern_or_a_folder_covers_it():
    changed = ["src/a.py", "cases/x/y.toml", "docs/a.md", "justfile"]

    assert outside(changed, ["src/a.py", "cases/", "docs/*.md"]) == ("justfile",)


def test_an_entry_with_brackets_covers_the_path_it_spells():
    assert outside(["app/[id]/page.tsx"], ["app/[id]/page.tsx"]) == ()


def test_an_entry_with_brackets_is_still_read_as_a_set():
    changed = ["app/i/page.tsx", "app/d/page.tsx"]

    assert outside(changed, ["app/[id]/page.tsx"]) == ()


def test_an_entry_with_brackets_covers_no_other_file():
    changed = ["app/x/page.tsx"]

    assert outside(changed, ["app/[id]/page.tsx"]) == ("app/x/page.tsx",)


def test_a_drafted_case_allows_each_file_the_pull_request_changed():
    names = ("app/[id]/page.tsx", 'say "hi".txt', "back\\slash.txt", "a\ttab.txt")
    changed = tuple(("M", name) for name in names)
    pull = Merged(7, "fix/a", "Fix a", "Because.", "s", "m", changed, None)

    case = read("a", written(drafted("a", pull, ("just check",))))

    assert isinstance(case, Case)
    assert case.may_change == names
    assert outside(names, case.may_change) == ()


def test_a_run_not_made_did_not_pass():
    assert rate([Outcome("a", "passed"), Outcome("b", "failed")], 4) == 0.25


def test_the_installed_plugin_is_found_in_claude_codes_record():
    record = {"plugins": {"asdlc@asdlc": [{"installPath": "/x"}]}}

    assert installed_plugin(json.dumps(record)) == "/x"
    assert installed_plugin("{}") is None


def run_of(case: str, verdict: str, suite: int = 100, asked: int = 2) -> Run:
    return Run(suite, asked, suite + 5, case, verdict, 0.5, "", "m", "1.0")


def test_a_recorded_run_reads_back_and_a_line_that_is_not_one_is_counted():
    held = run_of("a", "passed")

    assert runs(f"{recorded(held)}\nnot json\n{{}}\n") == ((held,), 2)
    assert runs(None) == ((), 0)


def test_a_suite_is_judged_over_the_runs_it_was_asked_for():
    held = [run_of("a", "passed", 200), run_of("a", "refused"), run_of("b", "passed")]

    first, second = suites(held)

    assert (first.at, first.passed, first.asked, first.rate) == (100, 1, 2, 0.5)
    assert (second.at, second.rate, second.cost) == (200, 0.5, 0.5)


def line(verdict: str, at: int, suite: int = 100, asked: int = 6) -> Run:
    return Run(suite, asked, at, "a", verdict, 0.5, "why", "m", "1.0")


def not_recorded(at: int, suite: int = 100, asked: int = 6) -> Run:
    return Run(suite, asked, at, "not recorded", "not run", 0, "", "", "")


def test_a_run_skipped_after_a_refusal_is_given_as_not_recorded():
    held = [line("passed", at) for at in (101, 102, 103)] + [line("refused", 104)]

    every = counted(held)

    assert every == (*held, not_recorded(104), not_recorded(104))
    assert sum(run.verdict == "passed" for run in every) == 3


def test_a_run_an_interrupted_suite_did_not_reach_is_given_the_same_way():
    held = [line("passed", at) for at in (101, 102, 103)] + [line("failed", 104)]

    assert counted(held) == (*held, not_recorded(104), not_recorded(104))


@pytest.mark.parametrize("asked", [2, 1])
def test_a_suite_with_all_its_lines_gets_nothing_added(asked):
    held = (line("passed", 101, asked=asked), line("failed", 102, asked=asked))

    assert counted(held) == held


def test_each_suite_is_filled_in_by_what_it_was_asked_for_oldest_first():
    older = line("passed", 101, asked=2)
    newer = line("refused", 201, suite=200, asked=3)
    filled = not_recorded(201, suite=200, asked=3)

    every = counted([newer, older])

    assert every == (older, not_recorded(101, asked=2), newer, filled, filled)


def test_the_share_of_one_suite_that_passed_is_its_rate():
    held = [line("passed", 101), line("passed", 102), line("refused", 103)]

    every = counted(held)

    assert sum(run.verdict == "passed" for run in every) / len(every) == (
        suites(held)[0].rate
    )


def of(case: str, verdict: str, suite: int, asked: int) -> Run:
    return Run(suite, asked, suite + 1, case, verdict, 0.5, "", "m", "1.0")


def test_each_case_counts_its_runs_in_the_latest_suite_that_holds_it():
    old = [of("a", "failed", 100, 2), of("b", "failed", 100, 2)]
    alone = of("a", "passed", 200, 1)

    assert current([alone, *old]) == (old[1], alone)


def test_a_suite_that_is_no_cases_latest_adds_nothing():
    old = of("a", "failed", 100, 3)
    newer = of("a", "passed", 200, 1)

    assert current([old, newer]) == (newer,)


def test_runs_with_no_line_count_while_their_suite_is_a_cases_latest():
    held = [of("a", "passed", 100, 3), of("b", "refused", 100, 3)]
    again = of("b", "passed", 200, 1)

    assert current([*held, again]) == (held[0], not_recorded(101, asked=3), again)


def test_for_one_suite_the_runs_are_every_one_it_was_asked_for():
    held = [line("passed", 101), line("passed", 102), line("refused", 103)]

    assert current(held) == counted(held)
    assert current([]) == ()


def test_no_lines_give_no_runs():
    assert counted([]) == ()


@pytest.mark.parametrize(
    "change", [{"cost": "0.5"}, {"asked": None}, {"at": "now"}, {"why": 1}]
)
def test_a_line_edited_to_hold_the_wrong_thing_is_not_a_run(change):
    line = json.dumps(json.loads(recorded(run_of("a", "passed"))) | change)

    assert runs(line) == ((), 1)


@pytest.mark.parametrize(("cost", "held"), [(0.25, 0.25), (0.0, 0.0), (None, 5.0)])
def test_an_interrupted_run_failed_at_the_known_cost_or_the_limit(cost, held):
    outcome = interrupted("a", cost, 5.0, "m-1")

    assert outcome == Outcome("a", "failed", held, "interrupted", "m-1")
    assert rate([outcome], 1) == 0


def test_an_outcomes_verdict_is_one_of_the_results():
    assert Outcome("a", "not run").verdict is Result.NOT_RUN
    with pytest.raises(ValueError):
        Outcome("a", "skipped")
