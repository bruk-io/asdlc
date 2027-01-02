"""What GitHub knows and git does not: pull requests, their timelines and checks,
and what is on the `main` of a repository this one is not.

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
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from asdlc.io import git
from asdlc.io.git import Ran

# gh fills `{owner}` and `{repo}` from the repository it runs in.
_PULLS = "repos/{owner}/{repo}/pulls"
_SPACE = re.compile(r"\s*")
# What the name of an owner or a repository may hold.
_NAME = re.compile(r"[A-Za-z0-9_.-]+")
# How the error for a thing that is not there ends: `gh: Not Found (HTTP 404)`.
_NOT_FOUND = re.compile(r"HTTP 404\)?\Z")
# How many requests are made at once when many are needed.
_AT_ONCE = 8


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


def _past_space(answer: str, at: int) -> int:
    """Give where the white space that starts at `at` ends."""
    found = _SPACE.match(answer, at)
    return found.end() if found else at


def _values(answer: str) -> tuple[object, ...] | None:
    """Read JSON values printed one after another; None when anything else is there."""
    reader = json.JSONDecoder()
    values: list[object] = []
    at = _past_space(answer, 0)
    while at < len(answer):
        try:
            value, at = reader.raw_decode(answer, at)
        except ValueError:
            return None
        values.append(value)
        at = _past_space(answer, at)
    return tuple(values)


def _pages(answer: str) -> tuple[object, ...] | None:
    """Read pages of JSON arrays printed one after another, as one run of rows.

    gh 2.89.0 prints every page of `--paginate` as one array. A gh that prints
    an array for each page, back to back, is read as well. None when anything
    else is there.
    """
    pages = _values(answer)
    if pages is None:
        return None
    rows: list[object] = []
    for page in pages:
        if not isinstance(page, list):
            return None
        rows.extend(page)
    return tuple(rows)


def _pulls(answer: str) -> tuple[PullRow, ...] | None:
    """Read what the list of open pull requests printed; None when it is not that."""
    rows = _pages(answer)
    if rows is None:
        return None
    pulls = tuple(_pull(row) for row in rows)
    return None if None in pulls else tuple(pull for pull in pulls if pull)


# An open pull request and what a review of it needs: what a `PullRow` holds, then
# its title, the branch it is to be merged into, the newest commit of its own
# branch, and whether that branch is in another repository.
type OpenRow = tuple[str, int, str, bool, str, str, str, bool]


def _open_row(row: object) -> OpenRow | None:
    """Read an open pull request; None when GitHub left out what names it."""
    pull = _pull(row)
    base, commit = _field(row, "base", "ref"), _field(row, "head", "sha")
    if pull is None or not pull[1] or not base or not commit:
        return None
    # A fork that was deleted has no repository, so it is not this one either.
    here = _field(row, "base", "repo", "full_name")
    fork = _field(row, "head", "repo", "full_name") != here
    return (*pull, _field(row, "title"), base, commit, fork)


def _open_answer(root: Path) -> str | None:
    return _answer(root, "api", "--paginate", f"{_PULLS}?state=open&per_page=100")


def open_rows(root: Path) -> tuple[OpenRow, ...] | None:
    """List the open pull requests with what a review needs; None with no answer."""
    answer = _open_answer(root)
    listed = None if answer is None else _pages(answer)
    if listed is None:
        return None
    found = [read for row in listed if (read := _open_row(row))]
    return tuple(found) if len(found) == len(listed) else None


def open_row(root: Path, number: int) -> tuple[OpenRow, bool | None] | None:
    """Read one open pull request, and whether GitHub says it merges cleanly.

    GitHub works that out after it is first asked, and it is None until then. The
    whole answer is None when GitHub gave none, or the pull request is not open.
    """
    answer = _answer(root, "api", f"{_PULLS}/{number}")
    try:
        row = json.loads(answer) if answer is not None else None
    except ValueError:
        return None
    read = _open_row(row)
    if read is None or _field(row, "state") != "open":
        return None
    clean = row.get("mergeable") if isinstance(row, dict) else None
    return read, clean if isinstance(clean, bool) else None


# A comment on a pull request: who wrote it, when, its text and its link.
type CommentRow = tuple[str, int, str, str]


def _comments(root: Path, number: int) -> tuple[CommentRow, ...] | None:
    route = f"repos/{{owner}}/{{repo}}/issues/{number}/comments?per_page=100"
    answer = _answer(root, "api", "--paginate", route)
    rows = None if answer is None else _pages(answer)
    if rows is None:
        return None
    return tuple(
        (
            _field(row, "user", "login"),
            _time(_field(row, "created_at")) or 0,
            _field(row, "body"),
            _field(row, "html_url"),
        )
        for row in rows
    )


def comments(
    root: Path, numbers: Iterable[int]
) -> dict[int, tuple[CommentRow, ...]] | None:
    """Give each pull request's comments, oldest first.

    None when those of any one could not be read. A comment on a line of the code
    is not among them: GitHub keeps those apart.
    """
    asked = list(numbers)
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        read = list(pool.map(lambda number: _comments(root, number), asked))
    found = [each for each in read if each is not None]
    if len(found) != len(read):
        return None
    return dict(zip(asked, found, strict=True))


def open_pulls(root: Path) -> tuple[PullRow, ...] | None:
    """List the open pull requests, each as `(branch, number, link, draft or not)`.

    Every page is read, so more than 100 are all listed. A row that does not say
    whether it is a draft reads as not one.

    Return None when the program is not installed, not signed in, the repository
    has no GitHub remote, or what it printed is not the list asked for: the
    caller then knows the answer is missing, not empty.
    """
    answer = _open_answer(root)
    return None if answer is None else _pulls(answer)


def _link(answer: str) -> str:
    """Read the link from the one thing REST gave back; empty when there is none."""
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


def merge(root: Path, number: int, commit: str) -> Ran:
    """Merge a pull request with a merge commit, when its branch is at `commit`.

    GitHub compares the two itself and refuses when the branch has moved. When it
    worked, `out` is the merge commit and nothing else.
    """
    route = f"{_PULLS}/{number}/merge"
    fields = ("-f", f"sha={commit}", "-f", "merge_method=merge")
    ran = _run(root, "api", "-X", "PUT", route, *fields)
    if not ran.ok:
        return Ran(False, "", ran.err)
    try:
        return Ran(True, _field(json.loads(ran.out), "sha"), ran.err)
    except ValueError:
        return Ran(True, "", ran.err)


def set_ready(root: Path, number: int, ready: bool) -> Ran:
    """Mark a pull request ready for review, or make it a draft again.

    This stays on `pr ready`, so it does not work where only REST gets through:
    GitHub's REST API has no route that marks a pull request ready or makes it a
    draft again, and only GraphQL does.
    """
    undo = () if ready else ("--undo",)
    return _run(root, "pr", "ready", str(number), *undo)


def _time(value: object) -> int | None:
    """Read a time as GitHub writes it, in seconds; None when it is not one."""
    if not isinstance(value, str):
        return None
    try:
        return int(datetime.fromisoformat(value).timestamp())
    except ValueError:
        return None


def _field(row: object, *path: str) -> str:
    """Give the text at a path of keys; empty when it is not there."""
    for key in path:
        row = row.get(key) if isinstance(row, dict) else None
    return row if isinstance(row, str) else ""


# A closed pull request, as it is handed back: number, branch, author, when it
# was opened, when it was merged or None, its merge commit, draft or not, the
# branch it was merged into, the last commit of its own branch.
type ClosedRow = tuple[int, str, str, int, int | None, str, bool, str, str]


def closed_pulls(root: Path) -> tuple[ClosedRow, ...] | str:
    """List every closed pull request, merged or not.

    When the list was not given, give what the program said on stderr instead,
    which is empty when it ran and what it printed is not the list.
    """
    ran = _run(root, "api", "--paginate", f"{_PULLS}?state=closed&per_page=100")
    if not ran.ok:
        return ran.err
    rows = _pages(ran.out)
    if rows is None:
        return ""
    found = []
    for row in rows:
        if not isinstance(row, dict):
            return ""
        opened = _time(_field(row, "created_at"))
        branch = _field(row, "head", "ref")
        base = _field(row, "base", "ref")
        head = _field(row, "head", "sha")
        if opened is None or not branch or not isinstance(row.get("number"), int):
            return ""
        if not base or not head:
            return ""
        merged = _time(row.get("merged_at"))
        found.append(
            (
                row["number"],
                branch,
                _field(row, "user", "login"),
                opened,
                merged,
                _field(row, "merge_commit_sha"),
                row.get("draft") is True,
                base,
                head,
            )
        )
    return tuple(found)


def merged_pull(root: Path, number: int) -> tuple[str, str, str, str] | None:
    """Give a merged pull request's branch, title, body and merge commit.

    None when GitHub did not give it, or it is not merged.
    """
    answer = _answer(root, "api", f"{_PULLS}/{number}")
    try:
        row = json.loads(answer) if answer is not None else None
    except ValueError:
        return None
    merge = _field(row, "merge_commit_sha")
    if not merge or not _field(row, "merged_at"):
        return None
    return (
        _field(row, "head", "ref"),
        _field(row, "title"),
        _field(row, "body"),
        merge,
    )


def page(root: Path) -> str | None:
    """Give the address of the repository's page; None when GitHub did not say."""
    answer = _answer(root, "api", "repos/{owner}/{repo}")
    return None if answer is None else _link(answer) or None


def _pull_page(root: Path, number: int) -> str | None:
    """Give a pull request's page; empty when there is none, None when not known."""
    ran = _run(root, "api", f"{_PULLS}/{number}")
    if ran.ok:
        return _link(ran.out) or None
    return "" if _NOT_FOUND.search(ran.err) else None


def pull_pages(root: Path, numbers: Iterable[int]) -> dict[int, str | None]:
    """Give the page of each pull request named by its number.

    It is empty for a number that is no pull request's, and None for one GitHub
    did not answer for.
    """
    asked = sorted(numbers)
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        read = list(pool.map(lambda number: _pull_page(root, number), asked))
    return dict(zip(asked, read, strict=True))


# One thing on a timeline: GitHub's name for it, when, who, a commit's id,
# whether that commit is a merge, and the ids of its parents.
type EventRow = tuple[str, int, str, str, bool, tuple[str, ...]]


def _timeline(root: Path, number: int) -> tuple[EventRow, ...] | None:
    route = f"repos/{{owner}}/{{repo}}/issues/{number}/timeline?per_page=100"
    answer = _answer(root, "api", "--paginate", route)
    rows = None if answer is None else _pages(answer)
    if rows is None:
        return None
    found = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        # A commit is dated by its committer, a review by when it was sent.
        when = _time(
            _field(row, "created_at")
            or _field(row, "submitted_at")
            or _field(row, "committer", "date")
        )
        if when is None:
            continue
        kind = _field(row, "event")
        parents = row.get("parents")
        if not isinstance(parents, list):
            parents = []
        found.append(
            (
                kind,
                when,
                _field(row, "user", "login") or _field(row, "actor", "login"),
                _field(row, "sha") if kind == "committed" else "",
                len(parents) > 1,
                tuple(_field(parent, "sha") for parent in parents),
            )
        )
    return tuple(found)


def timelines(
    root: Path, numbers: Iterable[int]
) -> dict[int, tuple[EventRow, ...]] | None:
    """Give each pull request's timeline; None when any one could not be read."""
    asked = list(numbers)
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        read = list(pool.map(lambda number: _timeline(root, number), asked))
    found = [timeline for timeline in read if timeline is not None]
    if len(found) != len(read):
        return None
    return dict(zip(asked, found, strict=True))


def _listed_runs(answer: str) -> tuple[object, ...] | None:
    """Join the check runs of every page, each `id` once.

    None when there is no page, a page or a run is not what GitHub gives, or
    there are fewer runs than any page's `total_count` says.
    """
    pages = _values(answer)
    if not pages:
        return None
    runs: dict[int, object] = {}
    said = 0
    for page in pages:
        if not isinstance(page, dict):
            return None
        listed, total = page.get("check_runs"), page.get("total_count")
        if not isinstance(listed, list) or not isinstance(total, int):
            return None
        said = max(said, total)
        for run in listed:
            number = run.get("id") if isinstance(run, dict) else None
            if not isinstance(number, int):
                return None
            runs[number] = run
    return None if len(runs) < said else tuple(runs.values())


# A check run, as it is handed back: name, conclusion, start, check suite's id.
type CheckRow = tuple[str, str, int, int]


def _suite(run: object) -> int | None:
    """Give the id of a run's check suite; None when it has no integer one."""
    suite = run.get("check_suite") if isinstance(run, dict) else None
    number = suite.get("id") if isinstance(suite, dict) else None
    return number if isinstance(number, int) else None


def _check_runs(root: Path, sha: str) -> tuple[CheckRow, ...] | None:
    route = f"repos/{{owner}}/{{repo}}/commits/{sha}/check-runs?filter=all"
    answer = _answer(root, "api", "--paginate", f"{route}&per_page=100")
    runs = None if answer is None else _listed_runs(answer)
    if runs is None:
        return None
    found = []
    for run in runs:
        suite = _suite(run)
        if suite is None:
            return None
        found.append(
            (
                _field(run, "name"),
                _field(run, "conclusion"),
                _time(_field(run, "started_at")) or 0,
                suite,
            )
        )
    return tuple(found)


def check_runs(
    root: Path, shas: Iterable[str]
) -> dict[str, tuple[CheckRow, ...] | None]:
    """Give the check runs of each commit, as `(name, conclusion, started, suite)`.

    A commit whose runs could not be read has None.
    """
    asked = list(shas)
    with ThreadPoolExecutor(_AT_ONCE) as pool:
        read = list(pool.map(lambda sha: _check_runs(root, sha), asked))
    return dict(zip(asked, read, strict=True))


def _named(name: str) -> bool:
    """Say whether a name can be put into a route as one part of it."""
    return bool(_NAME.fullmatch(name)) and name not in (".", "..")


def holds_intent(root: Path, owner: str, repo: str) -> bool | None:
    """Ask whether a repository's `main` holds `intent/`; None when not known.

    The repository is the one named, not the one `root` is in. A file named
    `intent` is not the folder. An `intent/` that is not found is a no only when
    the repository's `main` can be read, since GitHub also says not found for a
    repository the program may not see. Both requests are GETs.
    """
    if not (_named(owner) and _named(repo)):
        return None
    route = f"repos/{owner}/{repo}"
    try:
        listed = _run(root, "api", f"{route}/contents/intent?ref=main")
        if not listed.ok:
            if not _NOT_FOUND.search(listed.err):
                return None
            return False if _run(root, "api", f"{route}/branches/main").ok else None
        found = json.loads(listed.out)
    except ValueError:
        return None
    if isinstance(found, list):
        return True if found else None
    return False if isinstance(found, dict) else None
