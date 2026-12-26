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
    pushes,
    read_push,
    split_push,
)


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
    assert push_folders(command) == (folder,)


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
    assert push_folders(command) == ()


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
    assert push_folders(line.replace("git push", push)) == (folder,)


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
    assert push_folders(line) == folders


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

    assert push_folders(line) == (() if found is None else (found,))


@pytest.mark.parametrize(
    "line", ["git push -o 'a;b'", "git -C 'a;b' push", "A=$(date -u) git push"]
)
def test_a_plain_push_that_is_not_judged_today_still_is_not(line):
    assert push_folders(line) == ()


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
    assert push_folders(line) == ()


@pytest.mark.parametrize("line", [r"echo \; git push", r"echo \| git push"])
def test_what_todays_reading_takes_for_a_push_is_kept(line):
    assert push_folders(line) == ("",)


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
    assert push_folders(line) == ("",)


def test_a_line_too_deep_to_read_keeps_todays_answer():
    line = "git push; " + "$(" * 5000 + ")" * 5000

    assert push_folders(line) == ("",)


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

    assert push_folders(line) == ("a",)


def test_a_long_line_is_still_read():
    message = "word " * 10_000
    line = f'git commit -m "{message}" && (git -C b push)'

    assert push_folders(line) == ("b",)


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
    assert pushes(line) == tuple(Push(*push) for push in found)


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
    assert pushes(line) == tuple(found)


@pytest.mark.parametrize("line", ["git status", "git push -o 'a;b'"])
def test_a_line_with_no_push_to_judge_gives_none(line):
    assert pushes(line) == ()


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
        ("origin +a +b:c +:", named("origin", ("a", "b:c", ":"))),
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
    ],
)
def test_what_the_words_of_a_push_name(words, found):
    assert read_push(words.split()) == found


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
