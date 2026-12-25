"""Eval cases: written, read back, and drafted from a merged pull request."""

import pytest

from asdlc.domain.evals import Case, Merged, drafted, read, written

CASE = Case(
    "panel",
    'Build it.\n\n"""quoted""" and a \\ backslash\twith a tab\r\nend"',
    "abc123",
    ('just check "all"', "python -c 'print(1)'"),
    ("src/a.py", "tests/test_a.py"),
    "def456",
    ("tests/test_a.py",),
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


def test_a_case_from_a_pull_request_grades_with_the_tests_it_added_or_changed():
    case = drafted("a", merged(), ["just check"])

    assert case.prompt == "Fix a\n\nBecause."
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
