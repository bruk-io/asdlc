// Starts the view in its host.

import { App } from "@modelcontextprotocol/ext-apps";
import { review } from "./app.ts";

const app = new App(
  { name: "asdlc", version: "0.1.0" },
  { availableDisplayModes: ["inline", "fullscreen"] },
);
const host = review(app, document);
await app.connect();
host();
