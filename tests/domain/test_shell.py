import pytest

from asdlc.domain.shell import Part, parts, push_folder


@pytest.mark.parametrize(
    ("command", "folder"),
    [
        ("git push", ""),
        ("git push origin spec/claims", ""),
        ("git push -u origin HEAD", ""),
        ("FOO=bar git push", ""),
        ("just check && git push", ""),
        ("git add -A; git commit -m x; git push", ""),
        ("git -C /repo push", "/repo"),
        ("git -C '/my repo' push origin main", "/my repo"),
        ("git -c user.name=t -C /repo push", "/repo"),
        ("git --no-pager push", ""),
    ],
)
def test_where_a_command_pushes_from(command, folder):
    assert push_folder(command) == folder


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git commit -m 'git push later'",
        "echo git push",
        "git log --oneline | grep push",
        "git stash push",
        "gh pr create",
        "git -C /repo status",
        "echo 'unclosed",
        "",
    ],
)
def test_a_command_that_is_not_a_push(command):
    assert push_folder(command) is None


def words(command: str) -> list[tuple[str, ...]]:
    return [part.words for part in parts(command)]


def test_each_command_of_a_line_is_given_by_itself():
    line = "A=1 npm test && env gh pr merge 5; (git status) | cat\ngit log"

    assert words(line) == [
        ("npm", "test"),
        ("gh", "pr", "merge", "5"),
        ("git", "status"),
        ("cat",),
        ("git", "log"),
    ]


def test_quoted_words_and_here_documents_are_not_commands():
    line = "git commit -m 'then; gh pr merge' && cat <<'EOF'\ngh pr merge 1\nEOF\nls"

    assert [part[0] for part in words(line)] == ["git", "cat", "ls"]


def test_a_line_with_an_open_quote_is_still_split():
    assert ("gh", "pr", "merge") in words("echo 'open && gh pr merge")


def test_each_command_runs_where_cd_and_dash_c_put_it():
    found = parts("cd a && git -C b push; cd /x; git push")

    assert found == (
        Part(("git", "-C", "b", "push"), "a/b"),
        Part(("git", "push"), "/x"),
    )


@pytest.mark.parametrize(
    "line",
    [
        "echo hi # note\ngh pr merge 5",
        "# it's fine\ngh pr merge 5",
        "echo a#b; gh pr merge 5",
        "gh pr \\\n merge 5",
        "cat <<<word\ngh pr merge 5",
        "echo $((1<<n))\ngh pr merge 5",
        "echo '<<x'\ngh pr merge 5\nx",
    ],
)
def test_nothing_before_a_command_hides_it(line):
    assert words(line)[-1 if not line.endswith("x") else -2] == (
        "gh",
        "pr",
        "merge",
        "5",
    )


def test_a_message_from_a_here_document_in_quotes_is_not_a_command():
    line = "git commit -m \"$(cat <<'EOF'\ndon't \"gh pr merge\n EOF\n)\" && ls"

    assert not any(part[0] == "gh" for part in words(line))


def test_a_cd_inside_a_subshell_ends_with_it():
    found = parts("(cd a && ls); git push")

    assert [part.folder for part in found] == ["a", ""]
