"""The MCP server: the tools Claude has, those the view has, and the view itself.

A tool runs `asdlc` and passes on what it prints. Claude Desktop can run more than
one copy of the server, so nothing is kept from one call for the next.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context, MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations

from asdlc_mcp_app.command import Answer, Failed, Programs, run

VIEW = "ui://asdlc/review.html"
_READS = ToolAnnotations(read_only_hint=True)
_ACTS = ToolAnnotations(read_only_hint=False)

# How asdlc, and GitHub through it, say that a branch is not at the commit to merge.
_MOVED = ("its branch has moved since", "Head branch was modified")

type Row = dict[str, Any]


@dataclass(frozen=True)
class Settings:
    """What the app is set up with: a checkout, and where the programs are."""

    repository: Path
    programs: Programs = Programs()


def _result(*texts: str, data: Row | None = None) -> CallToolResult:
    content = [TextContent(type="text", text=text) for text in texts if text]
    return CallToolResult(content=list(content), structured_content=data)


def _said(answer: Callable[[], CallToolResult]) -> CallToolResult:
    """Give an answer, or the words that say why there is none."""
    try:
        return answer()
    except Failed as failed:
        text = TextContent(type="text", text=str(failed))
        return CallToolResult(content=[text], is_error=True)


def _rows(answer: Answer) -> list[Row]:
    if not isinstance(answer.found, list):
        raise Failed("asdlc did not print a list.")
    return answer.found


def _row(answer: Answer) -> Row:
    if not isinstance(answer.found, dict):
        raise Failed("asdlc did not print one record.")
    return answer.found


def _listed(name: str, items: list[Row]) -> str:
    """Word the list of items, one to a line."""
    if not items:
        return f"No documents wait for the owner in {name}."
    lines = (
        f"- {item['branch']} ({item['kind']}, {item['state']}): {item['title']} "
        f"{item['pull_request']}"
        for item in items
    )
    return "\n".join([f"Documents that wait for the owner in {name}:", *lines])


def build(settings: Settings) -> MCPServer:
    """Make the server for one checkout."""
    apps = Apps()
    html = files("asdlc_mcp_app").joinpath("view.html").read_text(encoding="utf-8")
    apps.add_html_resource(VIEW, html, name="asdlc review", prefers_border=True)
    own = settings.repository.name

    def ask(repository: str, noun: str, verb: str, *rest: str) -> Answer:
        """Run `asdlc` on the repository a call names, or the only one there is."""
        if repository not in ("", own):
            raise Failed(f"There is no repository '{repository}' here. There is {own}.")
        return run(settings.programs, settings.repository, noun, verb, *rest)

    @apps.tool(resource_uri=VIEW, title="Review documents", annotations=_READS)
    def open_review(
        ctx: Context, repository: str = "", branch: str = ""
    ) -> CallToolResult:
        """Show the owner the app where they review asdlc documents.

        It opens on the list of what waits for them or, when `branch` is one that
        `list_items` gives, on the documents of that branch. Only the owner can
        accept, comment on or send back documents, in the app. `repository` can be
        left out when there is only one.
        """

        def open_() -> CallToolResult:
            answer = ask(repository, "branch", "list")
            items = _rows(answer)
            listed = _listed(own, items)
            if branch and branch not in [item["branch"] for item in items]:
                raise Failed(f"{branch} does not wait for the owner.\n{listed}")
            if not client_supports_apps(ctx):
                return _result(listed, answer.warning)
            where = f"on {branch}" if branch else "on the list"
            return _result(
                f"The review app is open for the owner, {where}.",
                listed,
                answer.warning,
                data={
                    "repository": own,
                    "branch": branch or None,
                    "items": items,
                    "warning": answer.warning or None,
                },
            )

        return _said(open_)

    def list_items(repository: str = "") -> CallToolResult:
        """List the branches whose asdlc documents wait for the owner.

        Each is an intent, a spec, a plan, tasks or a closing that is not on `main`
        yet, and is waiting or was sent back.
        """

        def read() -> CallToolResult:
            answer = ask(repository, "branch", "list")
            return _result(_listed(own, _rows(answer)), answer.warning)

        return _said(read)

    def read_document(
        path: str, repository: str = "", branch: str = ""
    ) -> CallToolResult:
        """Read one asdlc document, whole, as it is written.

        `path` is such as `intent/<slug>/spec.md`. It is read on `main` or, when
        `branch` is one that `list_items` gives, as that branch proposes it. A path
        the branch does not have is answered with those it does.
        """

        def read() -> CallToolResult:
            if not branch:
                answer = ask(repository, "document", "show", "--", path)
                return _result(_row(answer)["text"], answer.warning)
            answer = ask(repository, "branch", "show", "--", branch)
            documents = {each["path"]: each for each in _row(answer)["documents"]}
            if path not in documents:
                raise Failed(
                    f"{branch} has no document '{path}'. It has: "
                    f"{', '.join(documents) or 'none'}."
                )
            return _result(documents[path]["text"], answer.warning)

        return _said(read)

    def for_view(
        repository: str,
        key: str,
        read: Callable[[Answer], object],
        noun: str,
        verb: str,
        *rest: str,
    ) -> CallToolResult:
        """Give the view what a command printed, under `key`."""

        def give() -> CallToolResult:
            answer = ask(repository, noun, verb, *rest)
            data = {
                "repository": own,
                key: read(answer),
                "warning": answer.warning or None,
            }
            return _result(f"The {key} for the view.", data=data)

        return _said(give)

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_READS)
    def view_items(repository: str) -> CallToolResult:
        """Give the view the items of a repository."""
        return for_view(repository, "items", _rows, "branch", "list")

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_READS)
    def view_item(repository: str, branch: str) -> CallToolResult:
        """Give the view one item in full."""
        return for_view(repository, "item", _row, "branch", "show", "--", branch)

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_READS)
    def view_documents(repository: str) -> CallToolResult:
        """Give the view every document on main."""
        return for_view(repository, "documents", _rows, "document", "list")

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_READS)
    def view_document(repository: str, path: str) -> CallToolResult:
        """Give the view one document on main, with its marks and links."""
        return for_view(repository, "document", _row, "document", "show", "--", path)

    def act(ctx: Context, repository: str, branch: str, *flags: str) -> CallToolResult:
        """Run `asdlc branch set`, for an owner who pressed a button in the view.

        Raises:
            Failed: the client shows no views, so nobody pressed one.
        """
        if not client_supports_apps(ctx):
            raise Failed(
                "Nothing was done. Only the owner accepts, comments on or sends back "
                "an item, with a button in the review app, and this client cannot "
                f"show it. They can do it on GitHub, on the pull request of {branch}."
            )
        answer = ask(repository, "branch", "set", *flags, "--", branch)
        data = {
            "repository": own,
            "done": _row(answer),
            "warning": answer.warning or None,
        }
        return _result("Done.", data=data)

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_ACTS)
    def accept_item(
        ctx: Context, repository: str, branch: str, commit: str
    ) -> CallToolResult:
        """Accept an item: merge it into main at the commit the owner was shown.

        When its branch has moved since, nothing is merged and `moved` is true.
        """

        def accept() -> CallToolResult:
            if not commit.strip():
                raise Failed("Nothing was merged: the commit that was read is missing.")
            return act(ctx, repository, branch, "--merged", f"--commit={commit}")

        answer = _said(accept)
        said = "".join(
            part.text for part in answer.content if isinstance(part, TextContent)
        )
        if answer.is_error and any(words in said for words in _MOVED):
            answer.structured_content = {"repository": own, "moved": True}
        return answer

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_ACTS)
    def comment_on_item(
        ctx: Context, repository: str, branch: str, message: str
    ) -> CallToolResult:
        """Put the owner's comment on an item's pull request."""
        return _said(lambda: act(ctx, repository, branch, f"--message={message}"))

    @apps.tool(resource_uri=VIEW, visibility=["app"], annotations=_ACTS)
    def send_item_back(
        ctx: Context, repository: str, branch: str, reason: str
    ) -> CallToolResult:
        """Send an item back, with the owner's reason as a comment."""
        flags = ("--sent-back", f"--message={reason}")
        return _said(lambda: act(ctx, repository, branch, *flags))

    server = MCPServer("asdlc-mcp-app", extensions=[apps])
    server.add_tool(list_items, title="List what waits", annotations=_READS)
    server.add_tool(read_document, title="Read a document", annotations=_READS)
    return server


def settings(args: list[str] | None = None) -> Settings:
    """Read how the app is set up from its command line."""
    parser = argparse.ArgumentParser(
        prog="asdlc-mcp-app",
        description="Serve asdlc documents for review in Claude Desktop, over stdio.",
    )
    parser.add_argument(
        "--repository",
        type=Path,
        required=True,
        help="the full path of a checkout of the repository to review",
    )
    for name in ("asdlc", "git", "gh"):
        parser.add_argument(
            f"--{name}", default=name, help=f"the full path of {name}, if not on PATH"
        )
    given = parser.parse_args(args)
    programs = Programs(given.asdlc, given.git, given.gh)
    return Settings(given.repository.expanduser().resolve(), programs)


def main() -> None:
    """Serve over stdio."""
    build(settings()).run("stdio")
