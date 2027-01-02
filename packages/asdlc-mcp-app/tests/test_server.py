"""The server, started as Claude Desktop starts it: a program spoken to on stdio."""

import json
import subprocess
import sys
from collections.abc import Callable, Iterator

import pytest

MIME = "text/html;profile=mcp-app"
SHOWS_VIEWS = {"extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": [MIME]}}}

type Ask = Callable[..., dict]
type Start = Callable[[dict], Ask]


@pytest.fixture
def start() -> Iterator[Start]:
    """Give a function that starts the server for a client with these capabilities."""
    started = []

    def connect(capabilities: dict) -> Ask:
        server = subprocess.Popen(
            [sys.executable, "-c", "from asdlc_mcp_app.server import main; main()"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        started.append(server)

        def send(message: dict) -> None:
            server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            server.stdin.flush()

        def ask(method: str, **params: object) -> dict:
            send({"id": 1, "method": method, "params": params})
            return json.loads(server.stdout.readline())["result"]

        ask(
            "initialize",
            protocolVersion="2025-06-18",
            capabilities=capabilities,
            clientInfo={"name": "test", "version": "0"},
        )
        send({"method": "notifications/initialized"})
        return ask

    yield connect
    for server in started:
        server.communicate(timeout=10)


def test_only_the_view_may_call_the_second_tool(start: Start) -> None:
    tools = {tool["name"]: tool for tool in start(SHOWS_VIEWS)("tools/list")["tools"]}
    assert set(tools) == {"open_trial", "press_trial_button"}
    assert "visibility" not in tools["open_trial"]["_meta"]["ui"]
    assert tools["press_trial_button"]["_meta"]["ui"]["visibility"] == ["app"]


def test_the_first_tool_names_a_view_that_can_be_read(start: Start) -> None:
    ask = start(SHOWS_VIEWS)
    tools = {tool["name"]: tool for tool in ask("tools/list")["tools"]}
    uri = tools["open_trial"]["_meta"]["ui"]["resourceUri"]
    [view] = ask("resources/read", uri=uri)["contents"]
    assert view["mimeType"] == MIME
    assert "No document is open." in view["text"]
    assert "csp" not in view.get("_meta", {}).get("ui", {})


@pytest.mark.parametrize(
    ("capabilities", "words"), [(SHOWS_VIEWS, "client says"), ({}, "does not say")]
)
def test_the_first_tool_answers_in_text(
    start: Start, capabilities: dict, words: str
) -> None:
    answer = start(capabilities)("tools/call", name="open_trial", arguments={})
    assert words in answer["content"][0]["text"]


def test_each_press_gets_an_answer_of_its_own(start: Start) -> None:
    ask = start(SHOWS_VIEWS)
    texts = [
        ask("tools/call", name="press_trial_button", arguments={})["content"][0]["text"]
        for _ in range(2)
    ]
    assert "press 1 " in texts[0]
    assert "press 2 " in texts[1]
