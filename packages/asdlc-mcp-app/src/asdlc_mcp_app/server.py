"""A trial: does Claude Desktop show a local view, and does its button work?

One tool opens the view. The other is marked for the view alone, so a host must
not offer it to Claude.
"""

from datetime import datetime
from importlib.resources import files
from itertools import count

from mcp.server.apps import Apps, client_supports_apps
from mcp.server.mcpserver import Context, MCPServer

VIEW = "ui://asdlc/trial.html"


def build() -> MCPServer:
    """Make the server, with the count of presses it has answered at none."""
    apps = Apps()
    presses = count(1)
    html = files("asdlc_mcp_app").joinpath("view.html").read_text(encoding="utf-8")
    apps.add_html_resource(VIEW, html, name="asdlc trial", prefers_border=True)

    @apps.tool(resource_uri=VIEW, title="Open the asdlc trial view")
    def open_trial(ctx: Context) -> str:
        """Open the asdlc trial view, which has one button and one link."""
        supports = "says" if client_supports_apps(ctx) else "does not say"
        return f"The trial view was asked for. This client {supports} it shows views."

    @apps.tool(resource_uri=VIEW, visibility=["app"], title="Answer the trial button")
    def press_trial_button() -> str:
        """Answer a press of the button in the trial view."""
        return f"The server answered press {next(presses)} at {datetime.now():%H:%M:%S}"

    return MCPServer("asdlc-mcp-app", extensions=[apps])


def main() -> None:
    """Serve over stdio."""
    build().run("stdio")
