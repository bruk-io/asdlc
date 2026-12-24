"""What GitHub knows and git does not: the open pull requests, and their branches.

Everything here goes through one program: the one the git config key `asdlc.gh`
names, and `gh` when the key is not set. Listing and opening pull requests, and
commenting on one, use GitHub's REST API, through `gh api`, because a Claude
Code remote session lets REST through and not GraphQL, which `gh pr list` and
`gh pr create` use.

GitHub opens a draft pull request on a branch whose only commit is empty: tried
on 2026-11-18, with pull request #101.
"""

import json
import re
import subprocess
from pathlib import Path

from asdlc.io import git
from asdlc.io.git import Ran

# gh fills `{owner}` and `{repo}` from the repository it runs in.
_PULLS = "repos/{owner}/{repo}/pulls"
_SPACE = re.compile(r"\s*")


def program(root: Path) -> str:
    """Give the program that is run for GitHub in this repository."""
    return git.setting(root, "asdlc.gh") or "gh"


def _run(root: Path, *args: str, stdin: str | None = None) -> Ran:
    """Run the program in the repository, and give how it ended."""
    try:
        named = program(root)
        done = subprocess.run(
            [named, *args], capture_output=True, text=True, cwd=root, input=stdin
        )
    except OSError as problem:
        return Ran(False, "", f"the program for GitHub could not be run: {problem}")
    return Ran(done.returncode == 0, done.stdout, done.stderr.strip())


def _answer(root: Path, *args: str) -> str | None:
    """Run the program and give what it printed; None when it is missing or fails."""
    ran = _run(root, *args)
    return ran.out if ran.ok else None


# An open pull request, as it is handed back: branch, number, link, draft or not.
type PullRow = tuple[str, int, str, bool]


def _pull(row: object) -> PullRow | None:
    """Read one pull request as REST gives it; None when it names no branch."""
    if not isinstance(row, dict) or not isinstance(row.get("head"), dict):
        return None
    branch = row["head"].get("ref")
    if not isinstance(branch, str):
        return None
    number, link = row.get("number"), row.get("html_url")
    return (
        branch,
        number if isinstance(number, int) else 0,
        link if isinstance(link, str) else "",
        row.get("draft") is True,
    )


def _pages(answer: str) -> tuple[object, ...] | None:
    """Read pages of JSON arrays printed one after another, as one run of rows.

    gh 2.89.0 prints every page of `--paginate` as one array. A gh that prints
    an array for each page, back to back, is read as well. None when anything
    else is there.
    """
    reader = json.JSONDecoder()
    rows: list[object] = []
    at = _SPACE.match(answer).end()
    while at < len(answer):
        try:
            page, at = reader.raw_decode(answer, at)
        except ValueError:
            return None
        if not isinstance(page, list):
            return None
        rows.extend(page)
        at = _SPACE.match(answer, at).end()
    return tuple(rows)


def _pulls(answer: str) -> tuple[PullRow, ...] | None:
    """Read what the list of open pull requests printed; None when it is not that."""
    rows = _pages(answer)
    if rows is None:
        return None
    pulls = tuple(_pull(row) for row in rows)
    return None if None in pulls else tuple(pull for pull in pulls if pull)


def open_pulls(root: Path) -> tuple[PullRow, ...] | None:
    """List the open pull requests, each as `(branch, number, link, draft or not)`.

    Every page is read, so more than 100 are all listed. A row that does not say
    whether it is a draft reads as not one.

    Return None when the program is not installed, not signed in, the repository
    has no GitHub remote, or what it printed is not the list asked for: the
    caller then knows the answer is missing, not empty.
    """
    answer = _answer(root, "api", "--paginate", f"{_PULLS}?state=open&per_page=100")
    return None if answer is None else _pulls(answer)


def _link(answer: str) -> str:
    """Read the link from the pull request REST gave back; empty when there is none."""
    try:
        opened = json.loads(answer)
    except ValueError:
        return ""
    link = opened.get("html_url") if isinstance(opened, dict) else None
    return link if isinstance(link, str) else ""


def open_draft(root: Path, branch: str, title: str, body: str) -> Ran:
    """Open a draft pull request for a branch, against main.

    When it worked, `out` is the pull request's link and nothing else. When it
    did not, `err` is what the program said. `-f` sends each field as a plain
    string, so a title or body that starts with `@` is not read as a file.
    """
    ran = _run(
        root,
        *("api", "-X", "POST", _PULLS),
        *("-f", f"title={title}", "-f", f"head={branch}", "-f", "base=main"),
        *("-f", f"body={body}", "-F", "draft=true"),
    )
    if not ran.ok:
        return Ran(False, "", ran.err)
    link = _link(ran.out)
    if not link:
        return Ran(False, "", f"{program(root)} opened it and printed no link")
    return Ran(True, link, ran.err)


def comment(root: Path, number: int, body: str) -> Ran:
    """Add a comment to a pull request.

    GitHub's REST API takes a pull request's comments on the issue of the same
    number. `body=@-` has the program read the body from stdin, so a long one is
    not an argument.
    """
    route = f"repos/{{owner}}/{{repo}}/issues/{number}/comments"
    return _run(root, "api", "-X", "POST", route, "-F", "body=@-", stdin=body)


def set_ready(root: Path, number: int, ready: bool) -> Ran:
    """Mark a pull request ready for review, or make it a draft again.

    This stays on `pr ready`, so it does not work where only REST gets through:
    GitHub's REST API has no route that marks a pull request ready or makes it a
    draft again, and only GraphQL does.
    """
    undo = () if ready else ("--undo",)
    return _run(root, "pr", "ready", str(number), *undo)
