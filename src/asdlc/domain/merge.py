"""Deciding what one command does to `main`, from its words and two facts.

This judges the command it is shown. An alias, a script or `bash -c` gets past
it: the hooks built on it stop accidents, and are no sandbox.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import NamedTuple

from asdlc.domain.shell import Part, split_push, still_set

MAIN = "main"
GRANT_COMMAND = "asdlc:allow-merge"


class Act(StrEnum):
    """What a command does that needs a person's grant."""

    MERGE = "merges a pull request or a branch"
    PUSH = "would move main"
    GRANT = "records a grant no person typed"


_ROUTE = re.compile(r"repos/.+/(pulls/[^/]+/merge|merges|git/refs/heads/main)$")
_MUTATIONS = ("mergePullRequest", "enablePullRequestAutoMerge", "mergeBranch")
_FILE = re.compile(r"\.[A-Za-z]*$")
_GIT_VALUES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace")


def _after_options(words: Sequence[str], with_value: Sequence[str]) -> list[str]:
    """Give the words from the first one that is not an option or its value."""
    at = 0
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in with_value else 1
    return list(words[at:])


def _settings(words: Sequence[str]) -> list[tuple[str, str]]:
    """Give the name and value of each `-c` among git's own options.

    A name's section and variable are lowered, as git matches them in any case.
    What is between them, such as a remote's name, stays as written.
    """
    found = []
    at = 0
    while at < len(words) and words[at].startswith("-"):
        if words[at] == "-c" and at + 1 < len(words):
            key, equals, value = words[at + 1].partition("=")
            section, *names = key.split(".")
            if equals and names:
                key = ".".join([section.lower(), *names[:-1], names[-1].lower()])
                found.append((key, value))
        at += 2 if words[at] in _GIT_VALUES else 1
    return found


def _method(words: Sequence[str]) -> str:
    """Give the HTTP method `gh api` would use for these arguments."""
    for at, word in enumerate(words):
        if word in ("-X", "--method") and at + 1 < len(words):
            return words[at + 1].upper()
        if word.startswith(("-X", "--method=")) and word not in ("-X", "--method"):
            return word.removeprefix("-X").removeprefix("--method=").upper()
    sends = ("-f", "-F", "--field", "--raw-field", "--input")
    return "POST" if any(word.startswith(sends) for word in words) else "GET"


def _gh_merges(words: Sequence[str]) -> bool:
    rest = _after_options(words, ("-R", "--repo"))
    if rest[:1] == ["pr"]:
        after = _after_options(rest[1:], ("-R", "--repo"))
        harmless = {"--help", "-h", "--disable-auto"}
        return after[:1] == ["merge"] and not harmless & set(after)
    if rest[:1] != ["api"]:
        return False
    if any(word.strip("/") == "graphql" for word in rest):
        return any(name in word for word in rest for name in _MUTATIONS)
    routes = (word.partition("?")[0].strip("/") for word in rest[1:])
    return any(map(_ROUTE.search, routes)) and _method(rest) != "GET"


def _names_main(refspec: str, branch: str) -> bool:
    """Say whether a refspec takes `main`: as its destination, or by matching."""
    if refspec.removeprefix("+") == ":":
        return True
    source, colon, target = refspec.removeprefix("+").partition(":")
    name = target if colon else source
    # A variable or a substitution is taken for the branch it usually names.
    name = branch if name in ("HEAD", "@") or "$" in name else name
    name = name.removeprefix("refs/").removeprefix("heads/")
    return name == MAIN or name == "*"


def _push_moves(
    args: Sequence[str],
    settings: Sequence[tuple[str, str]],
    branch: str,
    destination: str,
) -> bool:
    options, positional, repo = split_push(args)
    flags = still_set(options)  # the last of a flag and its `--no-` wins
    if "--dry-run" in flags:
        return False
    if "--all" in flags or "--mirror" in flags or "--branches" in flags:
        return True
    refspecs = positional[1:]  # the first is the remote
    if refspecs:
        return any(_names_main(refspec, branch) for refspec in refspecs)
    if "--tags" in flags:
        return False
    remote = positional[0] if positional else repo
    configured = [value for key, value in settings if key == "remote.origin.push"]
    if remote in ("", "origin") and configured:
        return any(_names_main(refspec, branch) for refspec in configured)
    if dict(settings).get("push.default") == "matching":
        return True
    return (destination or branch) == MAIN


def is_main(branch: str) -> bool:
    """Say whether a write to a named branch is a write to `main`.

    No name counts as `main`: such a write goes to the repository's default
    branch, which is often `main`.
    """
    return branch in ("", MAIN, f"refs/heads/{MAIN}")


def _runs_grant_hook(words: Sequence[str]) -> bool:
    """Say whether a command runs the hook that records a grant."""
    names = [word.rpartition("/")[2] for word in words]
    return any(
        names[at : at + 4] == ["asdlc", "hook", "run", "grant"]
        for at in range(len(names))
    )


def _asdlc_merges(words: Sequence[str]) -> bool:
    """Say whether a command runs `asdlc branch set` with `--merged`.

    `asdlc` can be any of the words, as in `uv run asdlc`, and flags can stand
    between the others.
    """
    names = [word.rpartition("/")[2] for word in words]
    if "asdlc" not in names:
        return False
    rest = iter(words[names.index("asdlc") + 1 :])
    # Each is looked for after the one before it.
    return all(word in rest for word in ("branch", "set", "--merged"))


def act(words: Sequence[str], branch: str, destination: str) -> Act | None:
    """Say what one command does that needs a grant; None when it does nothing such.

    `words` are the command's own, its program first. `branch` is the one checked
    out where it runs, and `destination` the branch a push with no refspec would
    update, empty when git does not say.
    """
    if not words:
        return None
    program, args = words[0].rpartition("/")[2], words[1:]
    if program == "gh" and _gh_merges(args):
        return Act.MERGE
    if _asdlc_merges(words):
        return Act.MERGE
    if program == "claude" and any(GRANT_COMMAND in word for word in args):
        return Act.GRANT
    if _runs_grant_hook(words):
        return Act.GRANT
    if program != "git":
        return None
    rest = _after_options(args, _GIT_VALUES)
    if rest[:1] != ["push"]:
        return None
    if _push_moves(rest[1:], _settings(args), branch, destination):
        return Act.PUSH
    return None


class Why(StrEnum):
    """Why a command is refused."""

    NO_GRANT = "no grant"
    SUBAGENT = "a subagent"
    TYPED_ONLY = "typed only"


@dataclass(frozen=True)
class Refusal:
    act: Act
    why: Why


def refusal(done: Sequence[Act], granted: bool, agent: str) -> Refusal | None:
    """Say why a call that does these things is refused; None when it is not.

    `granted` says whether a person typed the grant command in this session, and
    `agent` is a subagent's id, empty for the main agent. Nothing grants the
    recording of a grant: only the person's typing does that.
    """
    for one in done:
        if one is Act.GRANT:
            return Refusal(one, Why.TYPED_ONLY)
        if agent:
            return Refusal(one, Why.SUBAGENT)
        if not granted:
            return Refusal(one, Why.NO_GRANT)
    return None


def _switched(words: Sequence[str]) -> str:
    """Give the branch a `git switch` or `checkout` leaves; empty when unknown."""
    if words[:1] != ["git"]:
        return ""
    rest = _after_options(words[1:], _GIT_VALUES)
    verb, args = rest[:1], rest[1:]
    if verb not in (["switch"], ["checkout"]) or "--" in args:
        return ""
    for at, word in enumerate(args[:-1]):
        if word in ("-c", "-C", "-b", "-B", "--create", "--orphan"):
            return args[at + 1]
    named = [word for word in args if word == "-" or not word.startswith("-")]
    if len(named) != 1:
        return ""
    # `checkout` takes files too, and a file's name usually ends in an extension.
    return "" if verb == ["checkout"] and _FILE.search(named[0]) else named[0]


class Checkout(NamedTuple):
    """The repository a command runs in, and where that checkout stands."""

    root: str
    branch: str
    destination: str  # where a push with no refspec goes; empty when unknown


def acts(found: Sequence[Part], where: Mapping[str, Checkout]) -> tuple[Act, ...]:
    """Say what a line's commands do that needs a grant, in order.

    `where` gives the checkout of each folder a command runs in. A command in a
    folder it does not hold is neither judged nor followed for a branch switch.
    A branch switched to along the line is followed, in every folder of its
    repository.
    """
    now = {at.root: (at.branch, at.destination) for at in where.values()}
    before: dict[str, str] = {}
    done = []
    for part in found:
        if part.folder not in where:
            continue
        root = where[part.folder].root
        branch, destination = now[root]
        if one := act(part.words, branch, destination):
            done.append(one)
        if to := _switched(list(part.words)):
            to = before.get(root, "") if to == "-" else to
            before[root], now[root] = branch, (to, "")
    return tuple(done)
