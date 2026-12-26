"""What one command does to `main`."""

import pytest

from asdlc.domain.merge import Act, Checkout, Refusal, Why, act, is_main, refusal
from asdlc.domain.merge import acts as line_acts
from asdlc.domain.shell import parts


def acts(line: str, branch: str = "task/x", destination: str = "") -> set[Act]:
    found = (act(part.words, branch, destination) for part in parts(line))
    return {one for one in found if one}


@pytest.mark.parametrize(
    "line",
    [
        "gh pr merge 5 --merge",
        "npm test && gh pr merge",
        "gh -R o/r pr merge 5",
        "/opt/homebrew/bin/gh pr merge 5",
        "echo $(gh pr merge 5)",
        "gh api -X PUT repos/o/r/pulls/5/merge",
        "gh api --method=PUT /repos/{owner}/{repo}/pulls/5/merge",
        "gh api repos/o/r/merges -f base=main -f head=x",
        "gh api -XPATCH repos/o/r/git/refs/heads/main -f sha=abc",
        "gh api graphql -f query='mutation { mergePullRequest(input: {}) { x } }'",
        (
            "gh api graphql -f query='mutation { "
            "enablePullRequestAutoMerge(input: {}) { x } }'"
        ),
        "gh api graphql -f query='mutation { mergeBranch(input: {}) { x } }'",
        "gh api repos/o/r/merges --input body.json",
    ],
)
def test_each_way_of_merging(line):
    assert acts(line) == {Act.MERGE}


@pytest.mark.parametrize(
    "line",
    [
        "git push origin main",
        "git push origin HEAD:main",
        "git push origin +task/x:refs/heads/main",
        "git push origin +main",
        "git push --branches origin",
        "git push origin 'refs/heads/*:refs/heads/*'",
        "git push origin :main",
        "git push --delete origin main",
        "git push --all origin",
        "git push --mirror",
        "cd sub && git -C other push origin main",
        "git -c a=b push -o skip origin main",
        "git push origin :",
        "git push origin +:",
        "git -c push.default=matching push",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push origin",
        "git -c remote.origin.push=: push",
        "git -c remote.origin.push=task/x:main push",
        "git -c Remote.origin.Push=refs/heads/*:refs/heads/* push",
    ],
)
def test_each_way_a_push_moves_main(line):
    assert acts(line) == {Act.PUSH}


@pytest.mark.parametrize(
    "line",
    ["git push", "git push origin", "git push origin HEAD", "git push origin @"],
)
def test_a_bare_push_moves_main_when_that_is_where_it_goes(line):
    assert acts(line, branch="main", destination="main") == {Act.PUSH}
    assert acts(line) == set()


def test_a_branch_set_to_push_to_main_moves_it_with_no_refspec():
    assert acts("git push", destination="main") == {Act.PUSH}


@pytest.mark.parametrize(
    "line",
    [
        "git push -u origin task/x",
        "git push origin main:backup",
        "git push --tags",
        "git commit -m 'gh pr merge; git push origin main'",
        "git commit -F - <<'EOF'\ngh pr merge 5\nEOF",
        "gh pr view 5 --json mergeable",
        "gh pr create --title 'Merge main'",
        "gh api repos/o/r/pulls/5/merge",
        "git merge main",
        "claude -p 'hello'",
        "git -c push.default=matching push origin task/x",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push origin task/x",
        "git push --dry-run origin :",
        "git -c push.default=matching push -n",
        "git -c push.default=matching push --tags",
        "git -c remote.origin.push=task/x push",
        "git -c push.default=matching -c push.default=current push",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push other",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push --repo other",
        "git -c remote.origin.push=refs/heads/*:refs/heads/* push --repo=other",
    ],
)
def test_what_needs_no_grant(line):
    assert acts(line) == set()


def test_a_session_started_with_the_grant_command_is_its_own_act():
    assert acts("claude -p '/asdlc:allow-merge then merge 5'") == {Act.GRANT}


def along(line: str, branch: str = "task/x") -> set[Act]:
    found = parts(line)
    return set(line_acts(found, {p.folder: Checkout("/r", branch, "") for p in found}))


@pytest.mark.parametrize(
    "line",
    [
        "git push 2>&1",
        "git push origin 2>&1 | tail -5",
        "git push >/dev/null",
        "git push --force-with-lease 2>&1",
        "git push origin $(git branch --show-current)",
        'git push origin "$(git branch --show-current)"',
    ],
)
def test_a_redirect_or_a_substitution_hides_no_push_from_main(line):
    assert along(line, branch="main") == {Act.PUSH}
    assert along(line) == set()


@pytest.mark.parametrize(
    "line",
    [
        "git switch main && git push",
        "git checkout main && git merge task/x && git push",
        "git checkout main && git merge task/x && git push origin HEAD",
    ],
)
def test_a_branch_switched_to_is_followed(line):
    assert along(line) == {Act.PUSH}


def test_leaving_main_and_checking_out_a_file_are_followed_too():
    assert along("git switch -c task/y && git push", branch="main") == set()
    assert along("git checkout task/y && git push", branch="main") == set()
    assert along("git checkout README.md && git push", branch="main") == {Act.PUSH}


@pytest.mark.parametrize(
    "line",
    [
        'gh api -X PUT "repos/$REPO/pulls/$N/merge"',
        'out="$(gh pr merge 5 2>&1)"',
        "echo 5 | xargs gh pr merge",
        "diff <(gh pr merge 5) x",
    ],
)
def test_a_merge_inside_something_else(line):
    assert along(line) == {Act.MERGE}


def test_a_push_behind_a_timeout():
    assert along("timeout 60 git push origin main") == {Act.PUSH}


@pytest.mark.parametrize(
    ("line", "done"),
    [
        ("env -u GH_TOKEN git push origin main", Act.PUSH),
        ("command -p git push origin main", Act.PUSH),
        ("time -p git push origin main", Act.PUSH),
        ("/usr/bin/env git push origin main", Act.PUSH),
        ("/usr/bin/env gh pr merge 1", Act.MERGE),
        ("nice git push origin main", Act.PUSH),
        ("if false; then :; elif git push origin main; then :; fi", Act.PUSH),
        ("env -u GH_TOKEN gh pr merge 1", Act.MERGE),
        ("command -p gh pr merge 1", Act.MERGE),
        ("time -p gh pr merge 1", Act.MERGE),
        ("nice gh pr merge 1", Act.MERGE),
        ("if false; then :; elif gh pr merge 1; then :; fi", Act.MERGE),
    ],
)
def test_a_merge_or_a_push_behind_a_prefix(line, done):
    assert acts(line) == {done}


@pytest.mark.parametrize(
    "line",
    [
        "command -v git push origin main",
        "command -V gh pr merge 1",
        "env -u git push origin main",
    ],
)
def test_looking_a_program_up_or_unsetting_a_name_does_nothing(line):
    assert acts(line) == set()


@pytest.mark.parametrize(
    "line",
    [
        "env -C /repo git push",
        "env -C/repo git push",
        "env -iC /repo git push",
        "env --chdir /repo git push",
        "env --chdir=/repo git push",
    ],
)
def test_a_folder_given_to_env_is_not_followed(line):
    assert acts(line, branch="main", destination="main") == set()


@pytest.mark.parametrize(
    "line",
    [
        "gh pr merge --help",
        "gh pr merge 5 --disable-auto",
        "git push --dry-run origin main",
        "gh api repos/o/r/issues/1/comments -f body='mergePullRequest failed'",
    ],
)
def test_what_only_looks_like_it(line):
    assert along(line) == set()


@pytest.mark.parametrize(
    ("done", "granted", "agent", "why"),
    [
        ((Act.MERGE,), False, "", Why.NO_GRANT),
        ((Act.PUSH,), True, "a1", Why.SUBAGENT),
        ((Act.GRANT,), True, "", Why.TYPED_ONLY),
    ],
)
def test_why_a_call_is_refused(done, granted, agent, why):
    assert refusal(done, granted, agent) == Refusal(done[0], why)


def test_the_main_agent_with_a_grant_may_merge_and_push():
    assert refusal((Act.MERGE, Act.PUSH), True, "") is None
    assert refusal((), False, "a1") is None


@pytest.mark.parametrize(
    "line",
    [
        "asdlc hook run grant",
        "echo '{}' | uv run asdlc hook run grant",
    ],
)
def test_running_the_grant_hook_is_a_grant_nobody_typed(line):
    assert along(line) == {Act.GRANT}


def test_a_graphql_route_with_a_slash_is_still_graphql():
    assert along("gh api /graphql -f query='mutation { mergePullRequest }'") == {
        Act.MERGE
    }


@pytest.mark.parametrize(
    "line",
    ["(cd /tmp && ls); gh pr merge 5", "git checkout main && cd src && git push"],
)
def test_a_subshell_keeps_its_folder_and_a_switch_outlasts_a_cd(line):
    assert along(line)


@pytest.mark.parametrize("back", ["-", "release/plugin-2.0.1-dev"])
def test_leaving_main_again_on_the_same_line(back):
    for verb in ("checkout", "switch"):
        line = f"git {verb} main && git pull && git {verb} {back} && git push"
        assert along(line) == set()


@pytest.mark.parametrize("branch", ["", "main", "refs/heads/main"])
def test_no_branch_and_each_name_of_main_are_main(branch):
    assert is_main(branch)


def test_another_branch_is_not_main():
    assert not is_main("task/x")


@pytest.mark.parametrize(
    ("line", "done"),
    [
        ("x=`gh pr merge 1`", Act.MERGE),
        ('echo "`git push origin main`"', Act.PUSH),
        ("`git push origin main`", Act.PUSH),
        ("echo `echo \\`gh pr merge 1\\``", Act.MERGE),
        ("echo `date # now` `gh pr merge 1`", Act.MERGE),
        ('echo "`git push origin \\"main\\"`"', Act.PUSH),
        ('echo "${x:-`git push origin \\"main\\"`}"', Act.PUSH),
        ('echo "${x:-${y:-`git push origin \\"main\\"`}}"', Act.PUSH),
        ('echo $((`git push origin \\"main\\"`))', Act.PUSH),
        ('echo "${x:-`echo \\"; git push origin main; echo \\"`}"', Act.PUSH),
        # bash 3.2 keeps the backslash in quotes inside a `${...}` in quotes.
        (
            'echo $\'\\\'"\'; echo "${u+"`echo \\"; gh pr merge 1 #\\"`"}" # "',
            Act.MERGE,
        ),
        ('echo "${u+"${v+"`echo \\"; gh pr merge 1 #\\"`"}"}"', Act.MERGE),
        ('echo ${u+"${v+"`echo \\"; gh pr merge 1 #\\"`"}"}', Act.MERGE),
        (': $(( "`echo \\"; gh pr merge 1 >&2 #\\"`" ))', Act.MERGE),
    ],
)
def test_a_merge_or_a_push_in_backticks_needs_a_grant(line, done):
    assert along(line) == {done}
    assert refusal(tuple(along(line)), False, "") == Refusal(done, Why.NO_GRANT)


@pytest.mark.parametrize(
    "line", ['echo "`git branch --show-current`"', "x=`gh pr view 1`"]
)
def test_backticks_that_run_nothing_refused_need_no_grant(line):
    assert along(line) == set()


@pytest.mark.parametrize(
    ("line", "done"),
    [("x=`gh pr merge 1`", Act.MERGE), ("`git push origin main`", Act.PUSH)],
)
def test_a_grant_covers_backticks_for_the_main_agent_alone(line, done):
    assert refusal(tuple(along(line)), True, "") is None
    assert refusal(tuple(along(line)), True, "a1") == Refusal(done, Why.SUBAGENT)


def test_a_push_in_a_folder_with_no_checkout_is_not_judged():
    found = parts("git status && cd /other && git push origin main")
    assert line_acts(found, {"": Checkout("/r", "task/x", "")}) == ()


MENTION = "never $(gh pr merge 5)"
GH_WRITES = [
    f"gh {noun} {verb}"
    for noun, verbs in (
        ("pr", ("create", "edit", "comment", "review")),
        ("issue", ("create", "edit", "comment")),
    )
    for verb in verbs
]


@pytest.mark.parametrize(
    "line",
    [
        "gh pr create --body 'Do not run $(gh pr merge 5) yourself'",
        "git commit -m 'never $(git push origin main)'",
        f"git commit -am '{MENTION}'",
        f"git commit --message='{MENTION}'",
        f"git commit --message '{MENTION}'",
        f"git commit -m'{MENTION}'",
        f"git commit -am'{MENTION}'",
        f"git -C sub -c a=b commit --amend -m '{MENTION}'",
        f"timeout 5 git commit -m '{MENTION}'",
        *(
            f"{command} {option} '{MENTION}'"
            for command in GH_WRITES
            for option in ("--body", "--title", "-b", "-t")
        ),
        f"gh pr create --body='{MENTION}'",
        f"gh pr create --title='{MENTION}'",
        "echo \"$(git commit -m '$(gh pr merge 5)')\"",
    ],
)
def test_single_quoted_text_of_a_message_needs_no_grant(line):
    assert acts(line) == set()


@pytest.mark.parametrize(
    "line",
    [
        "echo $(gh pr merge 5)",
        'echo "$(gh pr merge 5)"',
        "echo \"'$(gh pr merge 5)'\"",
        "git commit -m \"'$(gh pr merge 5)'\"",
        "git commit -m \\'$(gh pr merge 5)\\'",
        "git commit -m x # '\ngit commit -m $(gh pr merge 5) # '",
        "cat <<EOF\n'\nEOF\ngit commit -m \"$(gh pr merge 5)\" # '",
        "git commit -m $'it\\'s' -m \"$(gh pr merge 5)\" -m '",
        "bash -c 'x=$(gh pr merge 5)'",
        "\"$BASH\" -c 'x=$(gh pr merge 5)'",
        "eval '$(gh pr merge 5)'",
        "eval \"$(echo '$(gh pr merge 5)')\"",
        "bash -c \"$(echo 'x=$(gh pr merge 5)')\"",
        "ssh host 'x=$(gh pr merge 5)'",
        "echo '$(gh pr merge 5)' | sh",
        "gh pr create --label '$(gh pr merge 5)'",
        "git commit -m '$('\"$(gh pr merge 5)\"')'",
        "git commit -m 'costs $('\"$(gh pr merge 5)\"",
        "gh pr create --body 'costs $('\"$(gh pr merge 5)\"",
        "git commit -F '$(gh pr merge 5)'",
        # Split apart by the words, though `bash` runs what `echo` writes.
        'bash -c "$(echo "x; git commit -m " \'$(gh pr merge 5)\')"',
        "git commit -m x -- '$(gh pr merge 5)'",
        "git tag -m '$(gh pr merge 5)' v1",
        "/bin/bash -c \"git commit -m '$(gh pr merge 5)'\"",
        "bash -c \"`echo git` commit -m '$(gh pr merge 5)'\"",
        "ssh host true ';' git commit -m '$(gh pr merge 5)'",
        "ssh host cd /repo '&&' git commit -m '$(gh pr merge 5)'",
        "ssh host cd /repo \\&\\& git commit -m '$(gh pr merge 5)'",
        "echo true ';' git commit -m '$(gh pr merge 5)' | sh",
        "echo ';' git commit -m '$(gh pr merge 5)' | sh",
        "ssh host true ';' gh pr create --body '$(gh pr merge 5)'",
        "ssh host true '|' gh pr comment -b '$(gh pr merge 5)'",
        "eval $(echo true ';' git commit -m '$(gh pr merge 5)')",
        "eval true ';' git commit -m '$(gh pr merge 5)'",
        "eval true \";\" git commit -m '$(gh pr merge 5)'",
        "eval true ';''' git commit -m '$(gh pr merge 5)'",
        "eval true \\; git commit -m '$(gh pr merge 5)'",
        "trap true ';' git commit -m '$(gh pr merge 5)'",
        "echo \"$(eval true ';' git commit -m '$(gh pr merge 5)')\"",
        "eval $(true) git commit -m '$(gh pr merge 5)'",
        "ssh $(cat host) git commit -m '$(gh pr merge 5)'",
        "eval $(git commit -m '$(gh pr merge 5)')",
        "bash -c \"$(echo '\"; git commit -m ' '\"' '$(gh pr merge 5)')\"",
        "git commit -m \"$(eval ': \")\"' git commit -m '$(gh pr merge 5)')\"",
        "eval \"$(git commit -m '$(gh pr merge 5)')\"",
        "bash -c \"$(gh pr create --body '$(gh pr merge 5)')\"",
        "ssh host '$(git commit -m \"$(gh pr merge 5)\")'",
    ],
)
def test_a_substitution_that_may_run_still_needs_a_grant(line):
    assert acts(line) == {Act.MERGE}


def test_a_trap_that_pushes_in_single_quotes_needs_a_grant():
    assert acts("trap 'x=$(git push origin main)' EXIT") == {Act.PUSH}
