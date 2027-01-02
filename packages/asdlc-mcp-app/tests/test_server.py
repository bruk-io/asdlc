"""The server, started as Claude Desktop starts it: a program spoken to on stdio."""

import json

import pytest

from tests.conftest import PRINTED, StandIn, Start

MIME = "text/html;profile=mcp-app"
SHOWS_VIEWS = {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": [MIME]}}}
SPEC = "intent/claims/spec.md"

FOR_CLAUDE = {
    "open_review": {},
    "list_items": {},
    "read_document": {"path": SPEC},
}
FOR_THE_VIEW = {
    "view_items": {"repository": "claims"},
    "view_item": {"repository": "claims", "branch": "spec/claims"},
    "view_documents": {"repository": "claims"},
    "view_document": {"repository": "claims", "path": SPEC},
}
EVERY = FOR_CLAUDE | FOR_THE_VIEW


def printed(name: str):
    return json.loads((PRINTED / f"{name}.json").read_text())


def text(answer: dict) -> str:
    return "\n".join(part["text"] for part in answer["content"])


def test_claude_sees_three_tools_and_every_tool_only_reads(start: Start) -> None:
    tools = {tool["name"]: tool for tool in start(SHOWS_VIEWS)("tools/list")["tools"]}
    hidden = {
        name
        for name, tool in tools.items()
        if tool.get("_meta", {}).get("ui", {}).get("visibility") == ["app"]
    }
    assert set(tools) - hidden == set(FOR_CLAUDE)
    assert hidden == set(FOR_THE_VIEW)
    assert all(tool["annotations"]["readOnlyHint"] for tool in tools.values())
    assert all("repository" in t["inputSchema"]["properties"] for t in tools.values())


def test_no_tool_asks_asdlc_for_more_than_to_list_or_show(
    start: Start, asdlc: StandIn
) -> None:
    ask = start(SHOWS_VIEWS)
    for name, arguments in EVERY.items():
        assert not ask("tools/call", name=name, arguments=arguments).get("isError")
    ask("tools/call", name="read_document", arguments={"path": SPEC, "branch": "b"})
    assert {call[1] for call in asdlc.calls()} == {"list", "show"}


def test_open_review_names_a_view_that_can_be_read(start: Start) -> None:
    ask = start(SHOWS_VIEWS)
    tools = {tool["name"]: tool for tool in ask("tools/list")["tools"]}
    uri = tools["open_review"]["_meta"]["ui"]["resourceUri"]
    [view] = ask("resources/read", uri=uri)["contents"]
    assert view["mimeType"] == MIME
    assert "<script" in view["text"]
    assert "csp" not in view.get("_meta", {}).get("ui", {})


@pytest.mark.parametrize("branch", ["", "spec/claims"])
def test_open_review_gives_the_view_the_list_and_where_to_open(
    start: Start, branch: str
) -> None:
    answer = start(SHOWS_VIEWS)(
        "tools/call", name="open_review", arguments={"branch": branch}
    )
    assert answer["structuredContent"] == {
        "repository": "claims",
        "branch": branch or None,
        "items": printed("branch-list"),
        "warning": None,
    }
    assert "is open" in text(answer)


def test_with_no_views_open_review_answers_with_the_list(start: Start) -> None:
    ask = start({})
    opened = ask("tools/call", name="open_review", arguments={})
    listed = ask("tools/call", name="list_items", arguments={})
    assert text(opened) == text(listed)
    assert "is open" not in text(opened)
    [item] = printed("branch-list")
    for part in (item["branch"], item["state"], item["title"], item["pull_request"]):
        assert part in text(opened)


def test_a_branch_that_does_not_wait_is_not_opened(start: Start) -> None:
    answer = start(SHOWS_VIEWS)(
        "tools/call", name="open_review", arguments={"branch": "spec/other"}
    )
    assert answer["isError"]
    assert "spec/other does not wait" in text(answer)


def test_an_empty_list_is_said_in_words(start: Start, asdlc: StandIn) -> None:
    (asdlc.folder / "prints").write_text("[]")
    answer = start({})("tools/call", name="list_items", arguments={})
    assert text(answer) == "No documents wait for the owner in claims."


def test_a_document_is_read_whole_on_main_and_on_a_branch(start: Start) -> None:
    ask = start({})
    on_main = ask("tools/call", name="read_document", arguments={"path": SPEC})
    where = {"path": SPEC, "branch": "spec/claims"}
    proposed = ask("tools/call", name="read_document", arguments=where)
    assert text(on_main) == printed("document-show")["text"]
    assert text(proposed) == printed("branch-show")["documents"][0]["text"]
    assert text(on_main) != text(proposed)

    where["path"] = "intent/claims/plan.md"
    missing = ask("tools/call", name="read_document", arguments=where)
    assert missing["isError"]
    assert f"It has: {SPEC}." in text(missing)


@pytest.mark.parametrize(
    ("tool", "key", "name"),
    [
        ("view_items", "items", "branch-list"),
        ("view_item", "item", "branch-show"),
        ("view_documents", "documents", "document-list"),
        ("view_document", "document", "document-show"),
    ],
)
def test_the_view_gets_what_asdlc_printed(
    start: Start, asdlc: StandIn, tool: str, key: str, name: str
) -> None:
    (asdlc.folder / "warns").write_text("some are not links")
    arguments = FOR_THE_VIEW[tool]
    answer = start(SHOWS_VIEWS)("tools/call", name=tool, arguments=arguments)
    assert answer["structuredContent"] == {
        "repository": "claims",
        key: printed(name),
        "warning": "some are not links",
    }


@pytest.mark.parametrize("name", EVERY)
def test_a_failure_is_said_in_words_and_is_no_empty_list(
    start: Start, asdlc: StandIn, name: str
) -> None:
    ask = start(SHOWS_VIEWS)

    def refused(**also: str) -> str:
        answer = ask("tools/call", name=name, arguments=EVERY[name] | also)
        assert answer["isError"]
        assert "structuredContent" not in answer
        return text(answer)

    assert "no repository 'other' here" in refused(repository="other")
    (asdlc.folder / "fails").write_text("GitHub did not give the list")
    assert refused() == "Error: GitHub did not give the list"
    (asdlc.folder / "asdlc").unlink()
    assert "program asdlc was not found" in refused()
