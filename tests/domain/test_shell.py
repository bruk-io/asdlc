import time

import pytest

from asdlc.domain.shell import (
    CommittedPush,
    Folder,
    Part,
    Push,
    PushSplit,
    PushWords,
    commits_before_push,
    parts,
    programs,
    push_folder,
    push_folders,
    read_push,
    read_pushes,
    single_quoted,
    split_push,
)


def judged_folders(line: str) -> tuple[str, ...]:
    """Give the folder of each judged record of a line, once each."""
    found = push_folders(line)
    return tuple(dict.fromkeys(push.folder for push in found if push.judged))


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


@pytest.mark.parametrize(
    "prefix",
    [
        "env -u GH_TOKEN",
        "env --unset GH_TOKEN",
        "env -iu GH_TOKEN",
        "env -uFOOu",
        "env -uC",
        "env -i",
        "env -i A=1",
        "command -p",
        "time -p",
        "/usr/bin/env",
        "nice",
        "nice -n 5",
        "nice --adjustment 5",
        "/usr/bin/nice",
    ],
)
def test_a_prefix_and_its_options_are_not_the_program(prefix):
    assert words(f"{prefix} git push") == [("git", "push")]


def test_what_comes_after_elif_is_a_command():
    found = words("if false; then :; elif git push; then :; fi")

    assert ("git", "push") in found


@pytest.mark.parametrize(
    "line",
    [
        "command -v git push",
        "command -V gh pr merge 1",
        "command -pv git push",
        "env -C /repo git push",
        "env -C/repo git push",
        "env -iC /repo git push",
        "env -i -C /repo git push",
        "env --chdir /repo git push",
        "env --chdir=/repo git push",
    ],
)
def test_what_a_prefix_leaves_unread_gives_no_git_or_gh(line):
    assert not {part[0] for part in words(line)} & {"git", "gh"}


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


@pytest.mark.parametrize("separator", ["&&", "||", ";", "&", "|", "\n"])
def test_each_separator_ends_a_program(separator):
    assert programs(f"one -x {separator} two y") == ("one", "two")


def test_the_parentheses_of_a_subshell_end_a_program():
    assert programs("(one -x) && (two; three) | four") == (
        "one",
        "two",
        "three",
        "four",
    )


@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("! one", ("one",)),
        ("{ one; }", ("one",)),
        ("{ one; } && two", ("one", "two")),
        ("if one; then two; fi", ("one", "two")),
        (
            "if one; then two; elif three; then four; fi",
            ("one", "two", "three", "four"),
        ),
        ("if one; then two; else three; fi", ("one", "two", "three")),
        ("while one; do two; done", ("one", "two")),
        ("until one; do two; done < file", ("one", "two")),
        ("if ! (one); then two; fi", ("one", "two")),
    ],
)
def test_a_reserved_word_is_not_a_program(line, names):
    assert programs(line) == names


@pytest.mark.parametrize(
    "line",
    [
        "one >out two",
        "one > out two",
        "one 2>&1 two",
        "one >>out <in two",
        "one >|out &>all two",
        "one &>>all two",
        "one <<<word two",
        ">out one",
        "2>/dev/null one",
        "A=1 B+=$HOME C='x y' one",
        "one # two; three",
        "one 'a; two && three'",
        'one "a | two"',
        r"one a\; two",
        "one \\\n  two",
        "on\\\ne",
    ],
)
def test_what_is_not_a_program_of_a_line(line):
    assert programs(line) == ("one",)


@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("./made.sh $X *.py", ("./made.sh",)),
        ("$TOOL --check", ("$TOOL",)),
        ("-x", ("-x",)),
        ("'if' one", ("if",)),
        ('"A=1" one', ("A=1",)),
        ("find . -name x", ("find",)),
        ("echo case for type which eval", ("echo",)),
        ("test -f install.sh && ./install", ("test", "./install")),
        ("echo '$(x) `y` ${z} ((' && one", ("echo", "one")),
        ("( (one) )", ("one",)),
        ("", ()),
        ("# only a comment", ()),
    ],
)
def test_names_are_given_as_read(line, names):
    assert programs(line) == names


@pytest.mark.parametrize(
    "item",
    [
        "echo `date`",
        "echo $(date)",
        'echo "$(date)"',
        "echo ${HOME}",
        "echo $'a'",
        "((n++))",
        'echo "(("',
        "$\\\n(date)",
        "[[ -f x ]]",
        "case x in y) z;; esac",
        "for f in a b; do z; done",
        "select f in a; do z; done",
        "coproc z",
        "diff <(a) b",
        "tee >(a)",
        "f() { z; }",
        "f () ( z )",
        "function f { z; }",
        "a=(1 2)",
        "a[0]=1",
        ". ./env",
        "source env",
        "eval z",
        "export A=1",
        "unset A",
        "alias z=y",
        "hash -r",
        "PATH=bin:$PATH",
        "PATH+=:bin z",
        "env PATH=bin z",
        "readonly PATH=bin",
        "echo 'open",
        'echo "open',
        "pip install z",
        "bash -c 'pip install z'",
        "uv pip in'stall' z",
        "command -v z",
        "command -V z",
        "command -pv z",
        "which z",
        "type z",
        "command source env",
        "sudo eval z",
        "timeout 5 which z",
        "time -p source env",
        "nohup command -v z",
    ],
)
def test_a_line_that_cannot_be_read_for_certain_gives_nothing(item):
    assert programs(f"one && {item}\ntwo") == ()


@pytest.mark.parametrize(
    ("line", "names"),
    [
        ("command one", ("command", "one")),
        ("env one", ("env", "one")),
        ("env A=1 B=2 one", ("env", "one")),
        ("env a.b=1 npm_config_x-y=1 one", ("env", "one")),
        ("exec one", ("exec", "one")),
        ("nohup one", ("nohup", "one")),
        ("sudo one", ("sudo", "one")),
        ("time one", ("time", "one")),
        ("time ! one", ("time", "one")),
        ("timeout 5 one", ("timeout", "one")),
        ('timeout "$LIMIT" one', ("timeout", "one")),
        ("xargs one", ("xargs", "one")),
        ("sudo timeout 5 env A=1 one", ("sudo", "timeout", "env", "one")),
        ("command -p one && two", ("command", "two")),
        ("env -i one && two", ("env", "two")),
        ("exec -a x one && two", ("exec", "two")),
        ("nohup --help && two", ("nohup", "two")),
        ("sudo -u x one && two", ("sudo", "two")),
        ("time -p one && two", ("time", "two")),
        ("timeout -k 1 5 one && two", ("timeout", "two")),
        ("timeout 5 -x one", ("timeout",)),
        ("xargs -0 one && two", ("xargs", "two")),
        ("timeout $OPTS 5 one", ("timeout",)),
        ("sudo A=1 one", ("sudo",)),
        ("exec >log", ("exec",)),
        ("timeout 5", ("timeout",)),
    ],
)
def test_a_command_that_runs_another(line, names):
    assert programs(line) == names


@pytest.mark.parametrize(
    "document",
    [
        "<<\\EOF\nbody\nEOF",
        "<<'END-1'\nbody\nEND-1",
        '<<"END.TXT"\nbody\nEND.TXT',
        "<<-EOF\n\tbody\n\tEOF",
        "<<EOF\nbody\n  EOF\nstill body\nEOF",
        "<<EOF\nbody \\\nEOF\nstill body\nEOF",
        "<<EO\\\nF\nbody\nEOF",
        "<<A <<B\nbody\nA\nmore\nB",
    ],
)
def test_no_line_of_a_here_document_is_a_program(document):
    assert programs(f"one {document}\ntwo") == ("one", "two")


def test_a_here_document_that_is_never_closed_runs_to_the_end():
    assert programs("one <<EOF\nbody\ntwo") == ("one",)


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
def test_a_push_found_today_is_the_one_folder(command, folder):
    assert judged_folders(command) == (folder,)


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
def test_a_command_that_is_not_a_push_has_no_folder(command):
    assert judged_folders(command) == ()


@pytest.mark.parametrize(
    "line",
    [
        "(git push)",
        "if true; then git push; fi",
        "true & git push",
        "time git push",
        "env git push",
    ],
)
@pytest.mark.parametrize(
    ("push", "folder"), [("git push", ""), ("git -C /repo push", "/repo")]
)
def test_a_push_behind_shell_syntax_is_found(line, push, folder):
    assert judged_folders(line.replace("git push", push)) == (folder,)


@pytest.mark.parametrize(
    ("line", "folders"),
    [
        ("git -C a push; git -C b push", ("a", "b")),
        ("git -C a push; (git -C b push)", ("a", "b")),
        ("(git -C b push); git -C a push", ("a", "b")),
        ("git push; (git push)", ("",)),
        ("git -C a -C b push & true", ("b",)),
    ],
)
def test_each_folder_of_a_line_is_given_once_and_todays_first(line, folders):
    assert judged_folders(line) == folders


@pytest.mark.parametrize(
    "line",
    [
        "git push",
        "A=1 B='x y' git push",
        "git -C /repo push",
        "A=1 git -C /repo push origin main",
        "just check && git push 2>&1 | tail",
        "git push -o 'a;b'",
        "git -C 'a;b' push",
        "A=$(date -u) git push",
    ],
)
def test_one_plain_push_is_as_push_folder_reads_it(line):
    found = push_folder(line)

    assert judged_folders(line) == (() if found is None else (found,))


@pytest.mark.parametrize(
    "line", ["git push -o 'a;b'", "git -C 'a;b' push", "A=$(date -u) git push"]
)
def test_a_plain_push_that_is_not_judged_today_still_is_not(line):
    assert judged_folders(line) == ()


@pytest.mark.parametrize(
    "line",
    [
        "# (git push)",
        "true # then git push",
        "echo ';' git push",
        "echo '; git push'",
        "echo '|' git push",
        "echo '| git push'",
        "echo '&' git push",
        "echo '& git push'",
        "echo '(' git push",
        "echo '(git push'",
        "echo ')' git push",
        "echo ') git push'",
        r"echo \; env git push",
        r"echo \| env git push",
        r"echo \& git push",
        r"echo \( git push",
        r"echo \) git push",
        "echo '$(git push)'",
        r'echo "\$(git push)"',
        r"echo \$\(git push\)",
        "echo $'\\'; (git push)'",
        "echo ${x:-; git push}",
        "a=(git push)",
        "a+=(\n  # it's\n  (git push)\n)",
        'echo "one\n(git push)\n"',
        'git commit -m "one\n\n(git push)\n"',
        "cat <<'EOF'\n(git push)\nEOF",
        "cat <<\\EOF\n(git push)\nEOF",
        "git commit -m \"$(cat <<'EOF'\n(git push)\nEOF\n)\"",
        "cat <<EOF\n(git push)",
        "cat <<'END.TXT'\n(git push)\nEND.TXT",
        "bash script.sh <<EOF\n(git push)\nEOF",
        "bash -c true <<EOF\n(git push)\nEOF",
        "bash <<A <<B\n(git push)\nA\ntrue\nB",
        "(git push) 'unclosed",
    ],
)
def test_text_is_not_taken_for_a_push(line):
    assert judged_folders(line) == ()


@pytest.mark.parametrize("line", [r"echo \; git push", r"echo \| git push"])
def test_what_todays_reading_takes_for_a_push_is_kept(line):
    assert judged_folders(line) == ("",)


@pytest.mark.parametrize(
    "line",
    [
        "bash <<EOF\n(git push)\nEOF",
        "sh <<'EOF'\n(git push)\nEOF",
        "zsh <<-EOF\n\t(git push)\n\tEOF",
        "sudo bash -euo pipefail <<EOF\n(git push)\nEOF",
        "bash -s one <<EOF && true\n(git push)\nEOF",
        "git -c user.name=$(id -un) push",
        "bash <<EOF\ngit push\nEOF",
        "echo $((1<<n))\n(git push)",
        "((x = 1<<n))\n(git push)",
        "((git push) )",
        'echo "$(git push)"',
        "a=($(git push))",
        "diff <(git push) b",
    ],
)
def test_a_push_the_shell_runs_is_found(line):
    assert judged_folders(line) == ("",)


def test_a_line_too_deep_to_read_keeps_todays_answer():
    line = "git push; " + "$(" * 5000 + ")" * 5000

    assert judged_folders(line) == ("",)


# Each of these has a push that only the second reading finds, after text that
# takes too long to read. Without a bound it is read through and "b" is given,
# so these fail on what is given, and no clock is read.
@pytest.mark.parametrize(
    "slow",
    [
        "$((" * 18 + ") )" * 18,  # each level read twice
        '"' + "$((" * 18 + ") )" * 18 + '"',
        "(" * 1000,  # each `((` read to the end of the line
    ],
)
def test_a_line_that_takes_too_long_to_read_keeps_todays_answer(slow):
    line = f"git -C a push; echo {slow}; (git -C b push)"

    assert judged_folders(line) == ("a",)


def test_a_long_line_is_still_read():
    message = "word " * 10_000
    line = f'git commit -m "{message}" && (git -C b push)'

    assert judged_folders(line) == ("b",)


@pytest.mark.parametrize(
    "line",
    [
        "x=`gh pr merge 1`",
        'echo "`gh pr merge 1`"',
        "`gh pr merge 1`",
        "echo `echo \\`gh pr merge 1\\``",
        "echo hi > `gh pr merge 1`",
        'echo hi 2> "`gh pr merge 1`"',
        'echo "$(echo `gh pr merge 1`)"',
        'echo "$(echo "`gh pr merge 1`")"',
        "echo $(`gh pr merge 1`)",
        "echo `gh pr merge 1",
        "echo `date # now` `gh pr merge 1`",
        "echo `# it's` `gh pr merge 1`",
        "echo $((1<<n))\n`gh pr merge 1`",
        "((x = 1<<n))\n`gh pr merge 1`",
        "cat <<<word\n`gh pr merge 1`",
        "cat <<'END-1'\nit's\nEND-1\necho `gh pr merge 1`",
        "echo a#b `gh pr merge 1`",
        'echo "# ${x:-`gh pr merge 1`}"',
        "echo \"'`gh pr merge 1`'\"",
    ],
)
def test_the_command_inside_backticks_is_given(line):
    assert words(line).count(("gh", "pr", "merge", "1")) == 1


@pytest.mark.parametrize(
    ("line", "read"),
    [
        ('echo "`git -C \\"a b\\" push`"', [("git", "-C", "a b", "push")]),
        ('echo ${x:-"`ls \\"a b\\"`"}', [("ls", "a b")]),
        ('echo `ls \\"a\\"`', [("ls", '"a"')]),
        ('echo "$(echo `ls \\"a\\"`)"', [("ls", '"a"')]),
        ('echo "${x:-`ls \\"a b\\"`}"', [("ls", '"a', 'b"'), ("ls", "a b")]),
    ],
)
def test_a_double_quote_is_unescaped_in_backticks_between_double_quotes(line, read):
    assert [found for found in words(line) if found[0] != "echo"] == read


def test_each_backtick_command_is_read_once_beside_the_line():
    assert words('echo "$(echo `date`)" `id`') == [
        ("date",),
        ("echo", "`date`"),
        ("id",),
        ("echo", "$(echo `date`)", "`id`"),
    ]


def test_a_cd_inside_backticks_ends_with_them():
    found = parts('cd a; echo "`cd b && ls`" "`git push`"')

    assert [(part.words[0], part.folder) for part in found] == [
        ("ls", "a/b"),
        ("git", "a"),
        ("echo", "a"),
    ]


@pytest.mark.parametrize(
    ("line", "given"),
    [
        ("echo '`gh pr merge 1`'", [("echo", "`gh pr merge 1`")]),
        (
            "echo $'it\\'s `gh pr merge 1`'",
            [("echo", "$'it\\'s", "`gh", "pr", "merge", "1`'")],
        ),
        ("echo \\`gh pr merge 1\\`", [("echo", "`gh", "pr", "merge", "1`")]),
        ('echo "\\`gh pr merge 1\\`"', [("echo", "\\`gh pr merge 1\\`")]),
        ("ls # `gh pr merge 1`", [("ls",)]),
        ("cat <<'EOF'\n`gh pr merge 1`\nEOF", [("cat",)]),
        (
            "cat <<\\EOF\n`gh pr merge 1`\nEOF",
            [("cat",), ("`gh", "pr", "merge", "1`"), ("EOF",)],
        ),
        (
            "cat <<'END-1'\n`gh pr merge 1`\nEND-1",
            [("cat",), ("`gh", "pr", "merge", "1`"), ("END-1",)],
        ),
        (
            "echo \"$(echo '`gh pr merge 1`')\"",
            [("echo", "`gh pr merge 1`"), ("echo", "$(echo '`gh pr merge 1`')")],
        ),
        (
            "echo '$(`gh pr merge 1`)'",
            [("`gh", "pr", "merge", "1`"), ("echo", "$(`gh pr merge 1`)")],
        ),
        (
            'echo "\\$(echo)" \'$(echo "`gh pr merge 1`")\'',
            [
                ("echo",),
                ("echo", "`gh pr merge 1`"),
                ("echo", "\\$(echo)", '$(echo "`gh pr merge 1`")'),
            ],
        ),
    ],
)
def test_backticks_the_shell_does_not_run_add_nothing(line, given):
    assert words(line) == given


@pytest.mark.parametrize(
    "line",
    [
        "((" * 50_000,  # each `((` asks where it closes
        "$((`a`" * 20_000,  # the same for `$((`
        "${" * 80_000 + "`a` " * 40_000,  # each pair asks what it is in
    ],
    ids=["parentheses", "arithmetic", "braces"],
)
def test_a_long_line_is_read_in_linear_time(line):
    start = time.process_time()

    parts(line)

    # Under a second of processor time when linear, and far over this when not.
    assert time.process_time() - start < 10


def test_the_characters_that_mark_a_backtick_are_taken_out_of_a_line():
    assert words("echo a\x010\x02b `id`") == [("id",), ("echo", "a0b", "`id`")]


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ("git push", [("", ())]),
        ("git push origin spec/a", [("", ("origin", "spec/a"))]),
        ("git -C /repo push -u origin HEAD", [("/repo", ("-u", "origin", "HEAD"))]),
        ("git push origin 'a b' 2>&1 | tail", [("", ("origin", "a b"))]),
        ("true && \\\n  git push origin spec/a # later", [("", ("origin", "spec/a"))]),
        ("(git push origin a)", [("", ("origin", "a"))]),
        ("bash <<EOF\ngit push origin a\nEOF", [("", ("origin", "a"))]),
        (
            "git push origin a; git push origin b",
            [("", ("origin", "a")), ("", ("origin", "b"))],
        ),
        ("git -C a push x; git -C b push y", [("a", ("x",)), ("b", ("y",))]),
        ("echo '; git push x;' && git push origin a", [("", ("origin", "a"))]),
    ],
)
def test_each_push_is_given_with_its_folder_and_words(line, found):
    judged = tuple(p._replace(written="") for p in push_folders(line) if p.judged)

    assert judged == tuple(Push(*push) for push in found)


@pytest.mark.parametrize(
    ("line", "found"),
    [
        (r"echo \; git push", [Push("", None)]),
        ("git push origin a; echo " + "(" * 1000, [Push("", None)]),
        # Today's reading takes the quoted text for a push, in another folder.
        ("echo 'x; git -C c push; y' && git push origin a", [Push("c", None)]),
        (
            "echo 'x; git -C c push; y' && git push origin a; git push origin b",
            [Push("c", None), Push("", ("origin", "a")), Push("", ("origin", "b"))],
        ),
    ],
)
def test_a_push_only_todays_reading_finds_has_no_words(line, found):
    assert push_folders(line) == tuple(found)


@pytest.mark.parametrize("line", ["git status", "git push -o 'a;b'"])
def test_a_line_with_no_push_to_judge_gives_none(line):
    assert push_folders(line) == ()


def test_options_are_split_from_the_rest_with_their_values():
    words = ("-f", "-o", "ci.skip", "--exec", "x", "origin", "--repo", "up", "a")

    assert split_push(words) == PushSplit(("-f",), ("origin", "a"), "up")


def named(remote="", refspecs=(), delete=False, tags=False, every_branch=False):
    return PushWords(remote, refspecs, delete, tags, every_branch)


@pytest.mark.parametrize(
    ("words", "found"),
    [
        ("", named()),
        ("origin", named("origin")),
        ("--repo up", named("up")),
        ("--repo=up", named("up")),
        ("--repo=up origin a", named("origin", ("a",))),
        ("origin a b:c :old", named("origin", ("a", "b:c", ":old"))),
        ("origin +a +b:c +:", named("origin", ("+a", "+b:c", "+:"))),
        ("origin tag v1 a", named("origin", ("refs/tags/v1:refs/tags/v1", "a"))),
        ("origin tag", named("origin", ("tag",))),
        ("--delete origin old", named("origin", ("old",), delete=True)),
        ("-d origin old", named("origin", ("old",), delete=True)),
        ("-fd origin old", named("origin", ("old",), delete=True)),
        ("-od origin a", named("origin", ("a",))),
        ("--tags origin", named("origin", tags=True)),
        ("--all origin", named("origin", every_branch=True)),
        ("--branches origin", named("origin", every_branch=True)),
        ("--mirror", named(every_branch=True)),
        ("-o ci.skip origin a", named("origin", ("a",))),
        ("--dry-run origin a", named("origin", ("a",))),
        ("-n origin a", named("origin", ("a",))),
        ("--recurse-submodules check origin", named("origin")),
        ("--recurse-submodules=check origin", named("origin")),
        ("--no-recurse-submodules origin", named("origin")),
        ("-fo ci.skip origin", named("origin")),
        ("-uo ci.skip origin a", named("origin", ("a",))),
        ("-foci.skip origin", named("origin")),
        ("-oo origin", named("origin")),
        ("--push-opt ci.skip origin", named("origin")),
        ("--recurse-sub check origin", named("origin")),
        ("--rece x --ex y origin", named("origin")),
        ("--rep up", named("up")),
        ("--rep=up", named("up")),
        ("--al origin", named("origin", every_branch=True)),
        ("--mirr", named(every_branch=True)),
        ("--ta origin", named("origin", tags=True)),
        ("--del origin old", named("origin", ("old",), delete=True)),
        # git refuses a start that two options have, so none is read into it.
        ("--re origin", named("origin")),
    ],
)
def test_what_the_words_of_a_push_name(words, found):
    assert read_push(words.split()) == found


# `^` stands before each `$(` that `single_quoted` is to give.
@pytest.mark.parametrize(
    "marked",
    [
        "echo '^$(a)'",
        "echo '^$(a) and ^$(b)' x'^$(c)'",
        "gh pr create --body 'Do not run ^$(gh pr merge 5) yourself'",
        "git commit -m 'never ^$(git push origin main)'",
        "git commit -m'^$(a)' --message='^$(b)'",
        "echo \"$(echo '^$(a)')\"",
        "echo $(echo '^$(a)')",
        "echo \"$(git commit -m '^$(a)')\"",
        "echo ${HOME} \"${x}\" '^$(a)'",
        "echo \\` '^$(a) `b`'",
    ],
)
def test_a_substitution_in_single_quotes_is_given(marked):
    command = marked.replace("^$(", "$(")
    pieces = marked.split("^")
    expected = {sum(map(len, pieces[:n])) for n in range(1, len(pieces))}
    assert expected
    assert single_quoted(command) == expected


@pytest.mark.parametrize(
    "command",
    [
        # Run by the shell, or no substitution in single quotes.
        "echo $(a)",
        'echo "$(a)"',
        "echo \"'$(a)'\"",
        "echo \\'$(a)\\'",
        'echo "\'" $(a) "\'"',
        "echo x # '\n$(a) # '",
        "cat <<EOF\n'\nEOF\n$(a) '",
        "cat <<EOF\n'$(a)'\nEOF",
        "cat <<'EOF'\n'$(a)'\n",
        "bash <<EOF\necho '$(a)'\nEOF",
        # Quoting that is not certain.
        "echo '$(a)' 'open",
        "echo '$(a)' \"open",
        "echo '$(a)' $(open",
        "echo $'x' '$(a)'",
        "echo $'it\\'s' '$(a)'",
        "cat <<\\EOF\nEOF\necho '$(a)'",
        "cat <<END-1\nEND-1\necho '$(a)'",
        "cat <<E'O'F\nEOF\necho '$(a)'",
        "cat <<2>x\n2\necho '$(a)'",
        'echo "$(case a in a) echo "\'$(gh pr merge 5)\'";; esac)"',
        'echo "`echo "\'$(gh pr merge 5)\'"`"',
        "echo `date` '$(a)'",
        'echo "${x:-"\'$(gh pr merge 5)\'"}"',
        "echo ${x#'}'} '$(a)'",
        "echo $(( '$(a)' ))",
        "(( x = '$(a)' ))",
        "echo $[ '$(a)' ]",
        "echo <(b)#' \n'$(a)'",
        "[[ x =~ (#\") ]]\n'$(a)'",
        "echo x\r#\"\n'$(a)'",
        "cat <<EOF \"$(\n)\"\n'$(a)'\nEOF",
        "x=$(cat <<EOF\nEOF)\necho \"\nEOF\n)\n'$(a)'\"",
        # Quoted, and run all the same.
        "echo >&'$(a)'",
        "echo >&2'$(a)'",
        "echo 1>&'$(a)'",
        "echo >& '$(a)'",
        "a['$(a)']=1",
        "a['$(a)']+=1",
        "a=(['$(a)']=1)",
        "a+=(x ['$(a)']=1)",
        "declare a['$(a)']=1",
        "echo $a['$(a)']",
        "echo $#a['$(a)']",
        "echo *(e:'$(a)':)",
        "x=(*(e:'$(a)':))",
        # zsh takes the `#` for part of a glob group, and the `"` after it quotes.
        "echo a(#\")\ngit commit -m '$(m 1)' #\"",
        "echo (a|#\")\ngit commit -m '$(m 1)' #\"",
        "echo (a| #\")\ngit commit -m '$(m 1)' #\"",
        "echo (a|\n#\")\ngit commit -m '$(m 1)' #\"",
        "echo <->#\"\ngit commit -m '$(m 1)' #\"",
        "echo a(b)#\"\ngit commit -m '$(m 1)' #\"",
        # A subscript left open holds what follows, blanks and all.
        'a[1 << b ]=1\necho "\nb\ngit commit -m \'$(m 1)\'" #"',
        'x[i << n ]=1\ngit log --grep "\nn\ngit commit -m \'$(m 1)\'" #"',
        'a[(1) << b ]=1\necho "\nb\ngit commit -m \'$(m 1)\'" #"',
        # Forms that are not read, though the `$(` here is quoted.
        "x=('$(a)')",
        "echo $((1+2)) '$(a)'",
        "((n = 1 << 2)); echo '$(a)'",
        "cat <<EOF\nit's $(b)\nEOF\necho '$(a)'",
        "cat <<-'EOF'\n\t\"\n\tEOF\necho '$(a)'",
        "cat <<\"EOF\"\n'\nEOF\necho '$(a)'",
        "cat <<<word '$(a)'",
        "echo a # don't\necho '$(a)'",
        "git commit -m \"$(cat <<'EOF'\nit's\nEOF\n)\" && echo '$(a)'",
        # A line continuation before what zsh reads by the character before it.
        "echo a(b)\\\n#\"\ngit commit -m '$(m 1)' #\"",
        "echo (a)\\\n#\"\ngit commit -m '$(m 1)' #\"",
        "echo <->\\\n#\"\ngit commit -m '$(m 1)' #\"",
        "echo *\\\n(e:'$(m 1)':)",
        "echo f\\\n(e:'$(m 1)':)",
        "echo \"f\"\\\n(e:'$(m 1)':)",
        "echo (f)\\\n(e:'$(m 1)':)",
        # bash 3.2 goes on at the next line after a syntax error in an array.
        "x=(a;# '\n$(m 1) # ')",
        "x=(;# '\n$(m 1) # ')",
        "x=(a|# '\n$(m 1) # ')",
        "x=(a&# '\n$(m 1) # ')",
        "x=(a<# '\n$(m 1) # ')",
        # zsh takes a `#` after an array for a comment.
        "x=(a)# '\n$(m 1) # '",
        # zsh takes this `((` for two subshells.
        "noglob ((cat <<EOF\nx))\n'$(m 1)'",
        # The `)` of a `case` pattern closes no `$(`.
        'echo "$(case a in a) echo "\'$(m 1)\'";; esac)"',
        'echo "`echo "\'$(m 1)\'"`"',
    ],
)
def test_no_substitution_is_given(command):
    assert single_quoted(command) == frozenset()


@pytest.mark.parametrize(
    "line",
    [
        "'$(a)' " * 100_000,
        '"$(' * 100_000,
        "a" * 1_000_000 + " '",
        "echo '" + "$(" * 500_000,
        '"' + "\\a" * 500_000,
    ],
)
def test_single_quotes_are_found_in_linear_time(line):
    start = time.process_time()

    single_quoted(line)

    assert time.process_time() - start < 10


def where(line):
    return [(push.folder, push.written, push.unknown) for push in read_pushes(line)]


@pytest.mark.parametrize("line", ["git push", "git push origin spec/a"])
def test_a_lone_plain_push_is_read_where_the_line_runs(line):
    (push,) = read_pushes(line)

    assert (push.dash_c, push.plain, push.folder, push.written) == ("", True, "", "")
    assert (push.unknown, push.moved) == (False, False)


@pytest.mark.parametrize("separator", [" && ", "; ", "\n"])
def test_a_push_runs_where_the_cd_before_it_leads(separator):
    (push,) = read_pushes(f"cd /x/repo{separator}git push -u origin spec/a")

    assert (push.dash_c, push.plain, push.moved) == ("", True, True)
    assert (push.folder, push.written, push.unknown) == ("/x/repo", "/x/repo", False)


@pytest.mark.parametrize(
    ("line", "folder", "written"),
    [
        ("cd a && cd b && git push", "a/b", "b"),
        ("cd /x; cd ../y; git push", "/x/../y", "../y"),
        ("cd a && cd /x && git push", "/x", "/x"),
        ("cd ~/clone && git push", "~/clone", "~/clone"),
        ("cd a && cd && git push", "~", "~"),
        ("cd -P -- a && git push", "a", "a"),
        ("cd 'my repo' && git push", "my repo", "my repo"),
        ("cd a 2>/dev/null && git push", "a", "a"),
        ("X=1 command cd a && git push", "a", "a"),
        ("if cd a; then git push; fi", "a", "a"),
        ("cd a && git -C b push", "a/b", "b"),
        ("cd a && git -C /x push", "/x", "/x"),
        ("cd a && git -C b -C c push", "a/b/c", "c"),
        ("git -C b push", "b", "b"),
        ('cd a && cd "" && git push', "a", "a"),
    ],
)
def test_the_folder_of_each_cd_and_git_c_adds_up(line, folder, written):
    assert where(line) == [(folder, written, False)]


@pytest.mark.parametrize(
    "line", ["echo cd a && git push", "env cd a; git push", "git commit -m 'cd a'"]
)
def test_what_is_not_a_cd_of_the_shell_moves_nothing(line):
    assert all(push.folder == "" and not push.moved for push in read_pushes(line))


def test_each_push_runs_where_the_line_has_got_to():
    found = read_pushes("git push; cd a && git push; git -C c push; cd b; git push")

    assert [(push.folder, push.moved) for push in found] == [
        ("", False),
        ("a", True),
        ("a/c", True),
        ("a/b", True),
    ]


@pytest.mark.parametrize(
    ("line", "written"),
    [
        ('cd "$DIR" && git push', "$DIR"),
        ("cd /x/$DIR && git push", "/x/$DIR"),
        ("cd ${DIR} && git push", "${DIR}"),
        ("cd $(pwd) && git push", "$(pwd)"),
        ("cd $(ls -d a; true) && git push", "$(ls -d a; true)"),
        ("cd `pwd` && git push", "`pwd`"),
        ("cd `ls -d a | head -1`/b && git push", "`ls -d a | head -1`/b"),
        ('cd "`pwd`" && git push', "`pwd`"),
        ("cd - && git push", "-"),
        ("pushd /x && git push", "/x"),
        ("pushd && git push", "pushd"),
        ("popd && git push", "popd"),
        ('git -C "$DIR" push', "$DIR"),
        ("git -C $(pwd) push", "$(pwd)"),
    ],
)
def test_a_folder_that_cannot_be_worked_out_is_marked(line, written):
    assert [(push.written, push.unknown) for push in read_pushes(line)] == [
        (written, True)
    ]


@pytest.mark.parametrize(
    "line",
    [
        'cd "$DIR" && cd b && git push',
        "cd - && git -C b push",
        "popd; cd b; git push",
        "pushd /x; cd b; git push",
    ],
)
def test_a_relative_folder_after_an_unknown_one_is_unknown(line):
    assert [push.unknown for push in read_pushes(line)] == [True]


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ('cd "$DIR" && cd /x && git push', "/x"),
        ("popd; cd ~/x; git push", "~/x"),
        ("cd - && git -C /x push", "/x"),
        ('git -C "$DIR" -C /x push', "/x"),
    ],
)
def test_an_absolute_folder_is_known_again(line, folder):
    assert [(push.folder, push.unknown) for push in read_pushes(line)] == [
        (folder, False)
    ]


def test_backticks_after_git_c_are_one_unknown_folder():
    (push,) = read_pushes("git -C `git rev-parse --show-toplevel` push")

    assert push.dash_c == push.written == "`git rev-parse --show-toplevel`"
    assert push.unknown


def test_the_commands_inside_a_substitution_after_cd_are_still_read():
    found = read_pushes("cd $(git push; pwd) && git -C b push")

    assert [(push.dash_c, push.unknown) for push in found] == [
        ("", False),
        ("b", True),
    ]


def test_a_cd_in_what_is_tried_as_arithmetic_is_taken_once():
    line = "echo $(( echo $(cd a && git push) ) ) && git push"

    assert [push.folder for push in read_pushes(line)] == ["a", ""]


@pytest.mark.parametrize(
    "line",
    [
        "cd a && git push",
        "true\ncd a\n  git push origin x",
        "cd a && git \\\npush",
        "bash <<EOF\ncd a\ngit push\nEOF",
        "true\ncat <<A; bash <<-B\ntext\nA\n\tcd a\n\tgit push\n\tB",
        "bash <<A\nbash <<B\ngit push\nB\nA",
        "cd a && git -C b -c x=y push",
        "A=1 time git push",
        'echo "$(git push)"',
    ],
)
def test_where_the_push_word_starts_is_given(line):
    (push,) = read_pushes(line)

    assert push.at == line.index("push")


@pytest.mark.parametrize(
    "line", ["echo 'unclosed", "git push; " + "$(" * 5000 + ")" * 5000, "ls", ""]
)
def test_a_line_that_cannot_be_read_or_has_no_push_gives_none(line):
    assert read_pushes(line) == ()


def runs(line):
    return [push.folder for push in read_pushes(line)]


@pytest.mark.parametrize(
    "line",
    [
        "(cd x); git push",
        "(cd x && ls) && git push",
        "echo $(cd x && ls) && git push",
        'echo "$(cd x)"; git push',
        "diff <(cd x) b; git push",
        "bash <<EOF\ncd x\nEOF\ngit push",
        "sh <<'EOF' && git push\ncd x\nEOF",
        "f() { cd x; }; git push",
        "f () {\n cd x\n}\ngit push",
        "f()\n{ cd x; }; git push",
        "function f { cd x; }; git push",
        "function f() { cd x; }; git push",
        "f() ( cd x ); git push",
        "f() if true; then cd x; fi; git push",
        "f() { { cd x; }; }; git push",
    ],
)
def test_a_cd_ends_with_the_shell_or_function_it_is_in(line):
    assert runs(line) == [""]


@pytest.mark.parametrize(
    "line",
    [
        "(cd x && git push)",
        "(cd x; ls; git push)",
        "echo $(cd x && git push)",
        "bash <<EOF\ncd x\ngit push\nEOF",
        "f() { cd x && git push; }",
        "function f { cd x; git push; }",
        "cd x && bash <<EOF\ngit push\nEOF",
        "(cd x; bash <<EOF)\ngit push\nEOF",
        "{ cd x; git push; } | cat",
        "ls | { cd x && git push; }",
        "cd x && git push & true",
    ],
)
def test_a_push_inside_runs_where_the_cd_there_led(line):
    assert runs(line) == ["x"]


@pytest.mark.parametrize(
    "line",
    [
        "cd x | cat; git push",
        "ls | cd x; git push",
        "ls | cd x | cat && git push",
        "cd x | git push",
        "cd x 2>&1 | tee log\ngit push",
        "cd x |& cat; git push",
        "{ cd x; ls; } | cat; git push",
        "{\n cd x\n ls\n} | cat\ngit push",
        "if true; then cd x; ls; fi | cat; git push",
        "while false; do cd x; done | cat; git push",
        "until true\ndo\n cd x\ndone | cat; git push",
        "for d in a b; do cd x; done | cat; git push",
        "case a in a) cd x;; esac | cat; git push",
    ],
)
def test_a_cd_in_a_pipeline_moves_nothing_after_it(line):
    assert runs(line) == [""]


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("cd x && ls & git push", ""),
        ("cd x || ls & git push", ""),
        ("cd x & git push", ""),
        ("cd x; ls & git push", "x"),
        ("cd x\nls & git push", "x"),
        ("cd x & cd y; ls & git push", "y"),
        ("cd a; cd x && ls & git push", "a"),
        ("{ cd x; ls; } & git push", ""),
        ("cd x && { ls; ls; } & git push", ""),
        ("cd x && if true; then ls; fi & git push", ""),
        ("cd x && for d in a; do ls; done & git push", ""),
        ("{ cd x; ls & git push; }", "x"),
    ],
)
def test_a_background_list_leaves_the_folder_as_it_was_before_it(line, folder):
    assert runs(line) == [folder]


@pytest.mark.parametrize(
    "line",
    [
        "{ cd x; }; git push",
        "{ cd x; ls; } && git push",
        "if true; then cd x; fi; git push",
        "for d in a; do cd x; done\ngit push",
        "ls | cat; { cd x; }; git push",
        "echo { && cd x; git push",
        "echo if | cat; cd x; git push",
        "f() { ls; }; cd x; git push",
    ],
)
def test_a_group_an_if_or_a_loop_on_its_own_keeps_where_it_led(line):
    assert runs(line) == ["x"]


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("cd x &&\nls & git push", ""),
        ("cd x ||\n\n# then\nls & git push", ""),
        ("ls |\ncd x; git push", ""),
        ("cd x |\ncat; git push", ""),
        ("cd x &&\n{ ls; } & git push", ""),
    ],
)
def test_a_new_line_after_an_operator_ends_nothing(line, folder):
    assert runs(line) == [folder]


@pytest.mark.parametrize(
    "line",
    [
        "cd x || git push",
        "cd x || exit 1; git push",
        "cd x &>log; git push",
        "cd x &>>log && git push",
        "cd x 2>&1; git push",
        "cd x >|log; git push",
    ],
)
def test_an_or_and_a_redirection_are_no_pipe_and_no_background(line):
    assert runs(line) == ["x"]


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("(cd x; case a in a) git push;; esac)", "x"),
        ("echo $(cd x; case a in a) git push;; b) ls;; esac)", "x"),
        ("(case a in a) cd x;; (b) ls;; esac); git push", ""),
        ("(cd x; case a in esac); git push", ""),
    ],
)
def test_the_end_of_a_case_pattern_closes_no_subshell(line, folder):
    assert runs(line) == [folder]


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("case a in a|b) cd x;; esac; git push", "x"),
        ("case a in a|b) cd x && git push;; esac", "x"),
        ("case $1 in -h|--help) cd /tmp/c && git push;; esac", "/tmp/c"),
        ("case a in b) ls;; a|c) cd x\ngit push;; esac", "x"),
        ("case a in\nb) ls\n;;\na | c)\ncd x\n;;\nesac\ngit push", "x"),
        ("case a in b) ls;& a|c) cd x; git push;; esac", "x"),
        ("case a in b) ls;;& a|c) cd x; git push;; esac", "x"),
        ("case a in b) ls;| a|c) cd x; git push;; esac", "x"),
        ("case a in (a|b) cd x;; esac; git push", "x"),
        ("(case a in a|b) cd x;; esac); git push", ""),
    ],
)
def test_the_bar_between_two_case_patterns_is_no_pipe(line, folder):
    assert runs(line) == [folder]


@pytest.mark.parametrize(
    "line",
    [
        "case a in a) cd x | cat; git push;; esac",
        "case a in b) ls;; a|c) cd x | cat; git push;; esac",
        "case a in (a|b) cd x | cat; git push;; esac",
    ],
)
def test_a_pipe_in_an_arm_of_a_case_is_still_a_pipe(line):
    assert runs(line) == [""]


def test_a_push_after_a_cd_that_ended_was_not_moved():
    (push,) = read_pushes('(cd "$DIR") && git push')

    assert (push.written, push.unknown, push.moved) == ("", False, False)


HERE = Folder("", True)


def committed(line: str) -> list[tuple[Folder, tuple[Folder, ...]]]:
    return [(push.folder, push.commits) for push in commits_before_push(line)]


@pytest.mark.parametrize(
    "commit",
    [
        "git commit -m x",
        "git commit --dry-run",
        "git merge x",
        "git merge --ff-only x",
        "git merge --abort x",
        "git rebase main",
        "git cherry-pick abc",
        "git revert abc",
        "git am fix.patch",
        "git pull",
        "git pull --ff-only origin x",
        "git pull -q",
        "git commit-tree abc -m x",
        "git subtree add --prefix=v url main",
        "git subtree merge --prefix v main",
        "git subtree pull -P v url main",
        "git subtree -P v split",
        "git -c user.name=t commit -m x",
        "( git commit -m x )",
        "if true; then git commit -m x; fi",
        "env git commit -m x",
        "time git commit -m x",
        "A=1 git commit -m x",
        "echo $(git commit -m x)",
        'echo "$(git commit -m x)"',
        "echo `git commit -m x`",
        'echo "`git commit -m x`"',
        "echo ${X:-`git commit -m x`}",
        "cat <<EOF\n$(git commit -m x)\nEOF\n",
        "cat <<EOF\n`git commit -m x`\nEOF\n",
        "bash <<'EOF'\ngit commit -m x\nEOF\n",
        "git commit -m \"$(cat <<'EOF'\nit's a `fix` (one\nEOF\n)\"",
        "git commit -m x >log 2>&1",
    ],
)
def test_a_command_that_can_commit_before_a_push_is_found(commit):
    assert committed(f"{commit}\ngit push") == [(HERE, (HERE,))]


@pytest.mark.parametrize(
    "line",
    [
        "git push",
        "git add -A && git push",
        "git push && git commit -m x",
        "git commit -m x",
        "git pull --ff-only && git push",
        "git pull --ff-only -q --quiet && git push",
        "git merge --abort && git push",
        "git rebase --quit && git push",
        "git cherry-pick --abort && git push",
        "git revert --quit && git push",
        "git am --abort && git push",
        "git subtree push -P v url merge && git push",
        "git stash && git push",
        "git push # git commit -m x",
        "# git commit -m x\ngit push",
        "echo 'git commit -m x' && git push",
        'echo "then; git commit -m x" && git push',
        "cat <<EOF\ngit commit -m x\nEOF\ngit push",
        "cat <<'EOF'\n$(git commit -m x)\nEOF\ngit push",
        "cat <<EOF\n\\$(git commit -m x)\nEOF\ngit push",
        "echo '$(git commit)' && git push",
        "echo '`git commit`' && git push",
        r"echo \$\(git commit\) && git push",
        r"echo \`git commit\` && git push",
        "echo ';' git commit x && git push",
        "a=(git commit) && git push",
        "",
    ],
)
def test_nothing_is_given_without_a_commit_before_a_push(line):
    assert commits_before_push(line) == ()


def test_a_substitution_in_a_word_keeps_the_word_whole():
    unknown = Folder("$(pwd)", False)

    assert committed("git -C $(pwd) commit -m x && git push") == [(HERE, (unknown,))]


@pytest.mark.parametrize(
    ("line", "push", "commit"),
    [
        ("cd a && git commit && git -C b push", "a/b", "a"),
        ("git -C a commit && git push", "", "a"),
        ("git -C a -C b commit && git -C /x push", "/x", "a/b"),
        ("cd /x && git commit && cd y && git push", "/x/y", "/x"),
        ("cd && git commit && git push", "~", "~"),
        ("cd -P a && git commit && git push", "a", "a"),
        ("(cd a && git commit) && git push", "", "a"),
        ("echo $(cd a && git commit) && git push", "", "a"),
        ("echo `cd a && git commit` && git push", "", "a"),
        ("bash <<EOF\ncd a\ngit commit\nEOF\ngit push", "", "a"),
        ("((cd a); git commit) && git push", "", ""),
    ],
)
def test_each_folder_is_where_cd_and_dash_c_put_it(line, push, commit):
    assert committed(line) == [(Folder(push, True), (Folder(commit, True),))]


@pytest.mark.parametrize(
    "change",
    [
        'cd "$DIR"',
        "cd $(pwd)",
        "cd `pwd`",
        "cd -",
        "pushd a",
        "popd",
        'cd "$DIR" && cd sub',
    ],
)
def test_a_folder_that_cannot_be_worked_out(change):
    ((push, (commit,)),) = committed(f"{change} && git commit && git push")

    assert (push.known, commit.known) == (False, False)


@pytest.mark.parametrize("path", ["/x", "~/x"])
def test_an_absolute_path_is_known_after_a_folder_that_is_not(path):
    line = f"popd && git commit && cd {path} && git push"
    ((push, (commit,)),) = committed(line)

    assert (push, commit.known) == (Folder(path, True), False)


@pytest.mark.parametrize("dash_c", ['"$DIR"', "`pwd`"])
def test_dash_c_that_cannot_be_worked_out(dash_c):
    ((push, (commit,)),) = committed(f"git commit && git -C {dash_c} push")

    assert (push.known, commit.known) == (False, True)


def test_each_push_is_given_the_commits_before_it():
    found = commits_before_push(
        "git push; git -C a commit; git push; git -C b merge x; git push"
    )

    assert found == (
        CommittedPush(HERE, (Folder("a", True),)),
        CommittedPush(HERE, (Folder("a", True), Folder("b", True))),
    )


@pytest.mark.parametrize("rest", ["echo 'open", "echo $(", "echo `open"])
def test_what_comes_before_a_fault_in_a_line_still_counts(rest):
    assert committed(f"git commit && git push; {rest}") == [(HERE, (HERE,))]


def test_a_line_that_takes_too_much_reading_does_not_raise():
    assert commits_before_push("$((" * 5000) == ()


@pytest.mark.parametrize(
    "line",
    [
        "x=$(case $(uname) in D) echo 1;; *) echo 0;; esac) git push -u origin HEAD",
        "$(case x in a) (echo) esac) git push",
        "$(case x in\na)\necho\n;;\nesac) git push",
    ],
)
def test_a_push_after_a_case_in_a_substitution_is_judged(line):
    assert judged_folders(line) == ("",)


@pytest.mark.parametrize(
    "line",
    [
        "$(case x in x) ;; esac) git -C d push && git push",
        "git push && $(case x in x) ;; esac) git -C d push",
    ],
)
def test_a_push_the_first_reading_misses_beside_one_it_finds_is_judged(line):
    assert judged_folders(line) == ("", "d")


@pytest.mark.parametrize(
    ("words", "delete", "tags", "every_branch"),
    [
        ("--no-delete --delete", True, False, False),
        ("--delete --no-delete -d", True, False, False),
        ("-fd --no-delete", False, False, False),
        ("--delete --no-d", True, False, False),
        ("--no-tags --tags", False, True, False),
        ("--all --no-mirror", False, False, True),
        ("--mirror --no-all", False, False, True),
        ("--all --no-all --mirror", False, False, True),
    ],
)
def test_the_last_of_a_flag_and_its_negation_is_read(words, delete, tags, every_branch):
    found = read_push(words.split())
    assert (found.delete, found.tags, found.every_branch) == (
        delete,
        tags,
        every_branch,
    )


@pytest.mark.parametrize(
    ("words", "remote"),
    [
        ("--repo up --no-repo", ""),
        ("--repo=up --no-repo --repo=fork", "fork"),
        ("--no-repo --repo up", "up"),
    ],
)
def test_no_repo_takes_back_the_repo_before_it(words, remote):
    assert read_push(words.split()).remote == remote


def _expansions(line):
    return [push.expansion for push in push_folders(line)]


@pytest.mark.parametrize(
    ("line", "word"),
    [
        ('git push origin "$BRANCH"', "$BRANCH"),
        ("git push origin ${B}:main", "${B}:main"),
        ("git push origin x$1", "x$1"),
        ('git push "$REMOTE" "$B"', "$REMOTE"),
        ("git push origin $=B", "$=B"),
        ("git push origin $((1 + 1))", "$((1 + 1))"),
        (
            "git push origin $(git branch --show-current)",
            "$(git branch --show-current)",
        ),
        (
            'git push origin "$(git branch --show-current)"',
            "$(git branch --show-current)",
        ),
        (
            "git push origin `git branch --show-current`",
            "`git branch --show-current`",
        ),
        (
            'git push origin "`git branch --show-current`"',
            '"`git branch --show-current`"'.strip('"'),
        ),
    ],
)
def test_a_push_gives_the_first_word_the_shell_would_expand(line, word):
    assert _expansions(line) == [word]


@pytest.mark.parametrize(
    "line",
    [
        "git push origin '$B'",
        "git push origin \\$B",
        'git push origin "\\$B"',
        "git push origin '`x`'",
        'git push origin "\\`x\\`"',
        "git push origin $'a'",
        "git push origin a$",
        'git push origin "a$"',
        "git -C $D push origin a",
        "A=$B git push origin a",
        "git push origin a > $LOG",
        "git push origin a # $B",
    ],
)
def test_a_push_with_nothing_to_expand_gives_no_word(line):
    assert set(_expansions(line)) == {""}


def _switches(line):
    return [[each.command for each in push.switches] for push in push_folders(line)]


def test_a_push_gives_the_switches_before_it_and_none_after_it():
    assert _switches("git switch a && git push; git checkout b") == [["git switch a"]]
    assert _switches("git push && git switch a") == [[]]
    assert _switches("git checkout -- f; git push") == [["git checkout -- f"]]


def test_a_switch_is_given_with_its_folder_and_the_push_with_its_own():
    line = 'git -C a switch x && cd "$D" && git checkout y; cd /r && git push'

    (push,) = push_folders(line)

    assert [each.folder for each in push.switches] == [
        Folder("a", True),
        Folder("$D", False),
    ]
    assert push.runs_in == Folder("/r", True)


def test_a_switch_of_a_repository_named_by_git_dir_is_in_an_unknown_folder():
    (push,) = push_folders("git --git-dir=/x/.git switch a && git push")

    assert [each.folder.known for each in push.switches] == [False]


@pytest.mark.parametrize(
    "line",
    ["cd x && git push", 'cd x && git commit -m "$(date)" && git push'],
)
def test_a_push_after_a_cd_is_judged_there_alone(line):
    assert judged_folders(line) == ("x",)


@pytest.mark.parametrize(
    "line",
    [
        "(cd x && git push); cat <<'EOF' | bash\ngit push\nEOF",
        'git commit -m "a\ngit push"; cd x && git push',
        # The part's own push is in a string, and a later one in it is read.
        'git push" >a & cd x && git push "; cd x && git push',
    ],
)
def test_todays_answer_is_kept_for_a_push_the_second_reading_did_not_read(line):
    assert judged_folders(line) == ("", "x")


@pytest.mark.parametrize(
    ("line", "folder"),
    [
        ("cd x || git push", "x"),
        ("cd x && git -C y push", "x/y"),
        ("cd x && git push -o 'a;b'", "x"),
        ("git -C x push; (git -C x push)", "x"),
    ],
)
def test_todays_answer_is_dropped_when_every_push_it_stands_for_is_read(line, folder):
    assert judged_folders(line) == (folder,)


@pytest.mark.parametrize(
    ("line", "records"),
    [
        ("git push", [("", "", False, True)]),
        ("git -C x push", [("x", "", False, True), ("x", "x", False, False)]),
        (
            "git -C x -C y push",
            [("y", "", False, True), ("x/y", "y", False, False)],
        ),
        ("cd x && git push", [("x", "x", False, True)]),
        ("cd - && git push", [("-", "-", True, True)]),
        ("git push; popd; git push", [("", "", False, True), ("", "popd", True, True)]),
    ],
)
def test_each_record_says_its_folder_and_whether_it_is_judged(line, records):
    found = [
        (push.folder, push.written, push.unknown, push.judged)
        for push in push_folders(line)
    ]

    assert found == records


@pytest.mark.parametrize(
    "line",
    [
        "x=`mkdir -p d && cd /tmp && pwd`; git push",
        "echo `true && cd /tmp && pwd`; git push",
        "echo `true; cd /tmp`\ngit push",
        "x=`true; cd /tmp; true` & git push",
        "x=`true; cd /tmp; true` | git push",
        "echo `a; cd x` `b; cd y`; git push",
        "x=` cd /tmp; true #`; true\ngit push",
        "echo `true; { cd /tmp; }` && git push",
    ],
)
def test_a_cd_inside_unquoted_backticks_moves_no_later_push(line):
    assert judged_folders(line) == ("",)


def test_a_push_inside_backticks_runs_where_the_cd_there_leads():
    assert "x" in judged_folders("echo `true && cd x && git push origin a; true`")


def test_a_cd_before_backticks_still_moves_the_push_after_them():
    assert judged_folders("cd x && echo `cd y; true` && git push") == ("x",)


@pytest.mark.parametrize(
    "line",
    [
        "cd /t && git --git-dir=/r/.git push origin a",
        "cd /t && git --work-tree /r push origin a",
        "cd /t && GIT_DIR=/r/.git git push origin a",
        "cd /t && GIT_WORK_TREE=/r git push origin a",
        "export GIT_DIR=/r/.git; cd /t; git push origin a",
    ],
)
def test_a_push_that_names_a_repository_is_judged_where_the_line_is_run_too(line):
    found = push_folders(line)

    assert {(push.folder, push.words) for push in found if push.judged} == {
        ("", ("origin", "a")),
        ("/t", ("origin", "a")),
    }


def test_a_push_after_a_cd_that_names_no_repository_is_judged_there_only():
    assert [push.folder for push in push_folders("cd /t && git push")] == ["/t"]


def assert_judged_as_one_line(continued: str, one_line: str) -> None:
    """Assert that a continued line gets every judged record of its one-line form."""
    wanted = [push for push in push_folders(one_line) if push.judged]
    found = push_folders(continued)

    assert wanted
    assert [push for push in wanted if push not in found] == []


# A `\` and a line break at each place a push can be continued: before `push`,
# the remote and the ref, inside `git` and `push`, and after the last word.
CONTINUED_PUSHES = (
    "git \\\npush origin spec/a",
    "git push \\\norigin spec/a",
    "git push origin \\\nspec/a",
    "gi\\\nt push origin spec/a",
    "git pu\\\nsh origin spec/a",
    "git push origin spec/a\\\n",
    "git push origin spec/a \\\n",
    "git push \\\n\\\norigin spec/a",
)


@pytest.mark.parametrize(
    "around",
    [
        "{}",
        "git -C w {}",
        "cd w && {}",
        "git push origin b && {}",
        "git push origin b; {}",
        "bash <<EOF\n{}\nEOF",
        "bash <<'EOF'\n{}\nEOF",
        "sh <<EOF\n{}\nEOF",
        'sh <<"EOF"\n{}\nEOF',
        "zsh <<EOF\n{}\nEOF",
        "zsh <<'EOF'\n{}\nEOF",
        "true\nbash <<-EOF\n\t{}\n\tEOF",
    ],
)
@pytest.mark.parametrize("push", CONTINUED_PUSHES)
def test_a_continued_push_is_judged_as_its_one_line_form(around, push):
    if around.startswith("git -C w"):  # the `-C` goes between `git` and `push`
        around, push = "{}", push.replace(" ", " -C w ", 1)
    line = around.format(push)

    assert_judged_as_one_line(line, line.replace("\\\n", ""))


@pytest.mark.parametrize(
    "line",
    [
        "true &\\\n& git push origin spec/a",
        "true && git push origin spec/a ;\\\n; true",
        "echo $\\\n(git push origin spec/a)",
        'echo "$\\\n(git push origin spec/a)"',
        'echo "$(git pu\\\nsh origin spec/a)"',
    ],
)
def test_a_line_continued_elsewhere_in_the_reading_is_judged_on_one_line(line):
    assert_judged_as_one_line(line, line.replace("\\\n", ""))


def test_a_comment_in_two_subshells_keeps_its_break_and_the_push_loses_its_own():
    comment = "((echo a; : # c \\\n"

    assert_judged_as_one_line(
        comment + " git push origin \\\nspec/a) )",
        comment + " git push origin spec/a) )",
    )


@pytest.mark.parametrize(
    "line",
    [
        'echo "git \\\npush origin spec/a"',
        "echo 'git pu\\\nsh origin spec/a'",
        'echo "x; git pu\\\nsh; y"',
        "cat <<EOF\ngit push origin \\\nspec/a\nEOF",
        "cat <<EOF\ngit pu\\\nsh\nEOF",
        "cat <<'EOF'\ngit push origin \\\nspec/a\nEOF",
        "ls \\\n-l",
    ],
)
def test_a_continued_line_that_pushes_nothing_is_judged_as_written(line):
    # Its parts are split at the line break, so each is what it was before.
    today = push_folder(line)

    assert judged_folders(line) == (() if today is None else (today,))


@pytest.mark.parametrize(
    "line",
    [
        'echo "x; git pu\\\nsh; y"',
        "cat <<EOF\ngit push origin \\\nspec/a\nEOF",
        "echo 'git pu\\\nsh origin spec/a'",
    ],
)
def test_continued_text_is_given_nothing(line):
    assert push_folders(line) == ()


@pytest.mark.parametrize(
    "line",
    [
        "echo # \\\ngit push origin spec/a",
        "echo a\\\\\ngit push origin spec/a",
    ],
)
def test_a_break_the_shell_keeps_joins_nothing(line):
    assert push_folders(line) == (Push("", ("origin", "spec/a")),)


# What stops the second reading from reaching the end of a line.
APOSTROPHE = "cat <<EOF\nit's\nEOF\n"
UNREADABLE = (
    'echo "\ngit push origin \\\nspec/a',
    "git push origin \\\nspec/a; echo 'open",
    "$((" * 40 + "\ngit push origin \\\nspec/a",
    APOSTROPHE + "git push origin \\\nspec/a; echo '",
    "echo $'a\\'b'; git push origin \\\nspec/a; echo '",
    'true # c \\\ngit push origin \\\nspec/a; echo "',
    APOSTROPHE + "true # c \\\ngit push origin \\\nspec/a; echo '",
)


@pytest.mark.parametrize("line", UNREADABLE)
def test_a_continued_push_on_a_line_that_cannot_be_read_is_judged(line):
    assert read_pushes(line) == ()
    assert "" in judged_folders(line)
