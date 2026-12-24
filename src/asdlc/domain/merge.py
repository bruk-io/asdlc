"""Deciding what one command does to `main`, from its words and two facts.

This judges the command it is shown. An alias, a script or `bash -c` gets past
it: the hooks built on it stop accidents, and are no sandbox.
"""

import re
from collections.abc import Sequence
from enum import StrEnum

MAIN = "main"
GRANT_COMMAND = "asdlc:allow-merge"


class Act(StrEnum):
    """What a command does that needs a person's grant."""

    MERGE = "merges a pull request or a branch"
    PUSH = "would move main"
    GRANT = "starts a session with the grant command typed for it"


_ROUTE = re.compile(
    r"repos/[^/]+/[^/]+/(pulls/[^/]+/merge|merges|git/refs/heads/main)$"
)
_MUTATIONS = ("mergePullRequest", "enablePullRequestAutoMerge", "mergeBranch")
# Options of `git push` that take the word after them.
_PUSH_VALUES = ("-o", "--push-option", "--repo", "--receive-pack", "--exec")
_GIT_VALUES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace")


def _after_options(words: Sequence[str], with_value: Sequence[str]) -> list[str]:
    """Give the words from the first one that is not an option or its value."""
    at = 0
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in with_value else 1
    return list(words[at:])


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
        return _after_options(rest[1:], ("-R", "--repo"))[:1] == ["merge"]
    if rest[:1] != ["api"]:
        return False
    if any(name in word for word in rest for name in _MUTATIONS):
        return True
    routes = (word.partition("?")[0].strip("/") for word in rest[1:])
    return any(map(_ROUTE.search, routes)) and _method(rest) != "GET"


def _names_main(refspec: str, branch: str) -> bool:
    """Say whether a refspec's destination is `main`."""
    source, colon, target = refspec.removeprefix("+").partition(":")
    name = target if colon else source
    name = branch if name in ("HEAD", "@") else name
    name = name.removeprefix("refs/").removeprefix("heads/")
    return name == MAIN or name == "*"


def _push_moves(args: Sequence[str], branch: str, destination: str) -> bool:
    flags, positional = [], []
    words = iter(args)
    for word in words:
        if word in _PUSH_VALUES:
            next(words, None)
        elif word.startswith("-"):
            flags.append(word)
        else:
            positional.append(word)
    if "--all" in flags or "--mirror" in flags or "--branches" in flags:
        return True
    refspecs = positional[1:]  # the first is the remote
    if refspecs:
        return any(_names_main(refspec, branch) for refspec in refspecs)
    if "--tags" in flags:
        return False
    return (destination or branch) == MAIN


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
    if program == "claude" and any(GRANT_COMMAND in word for word in args):
        return Act.GRANT
    if program != "git":
        return None
    rest = _after_options(args, _GIT_VALUES)
    if rest[:1] == ["push"] and _push_moves(rest[1:], branch, destination):
        return Act.PUSH
    return None
