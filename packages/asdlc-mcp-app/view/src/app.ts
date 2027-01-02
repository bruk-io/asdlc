// The view: it shows the document that a tool's result holds.

import { App, applyDocumentTheme } from "@modelcontextprotocol/ext-apps";
import { render, type Shown } from "./render.ts";

const app = new App({ name: "asdlc", version: "0.1.0" }, {});
const main = document.querySelector("main")!;

const isShown = (value: unknown): value is Shown =>
  typeof value === "object" && value !== null && "text" in value && "spans" in value;

app.ontoolresult = ({ structuredContent }) => {
  if (!isShown(structuredContent)) return;
  const drawn = render(structuredContent, document, ({ url }) => {
    if (url) void app.openLink({ url });
  });
  main.replaceChildren(drawn);
};
app.onhostcontextchanged = ({ theme }) => {
  if (theme) applyDocumentTheme(theme);
};

await app.connect();
const theme = app.getHostContext()?.theme;
if (theme) applyDocumentTheme(theme);
