// Builds the view into the one file the server sends, with its script and styles
// inside it. With --check it writes nothing, and fails when that file is not what
// this source builds.

import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url));
const VIEW = at("../src/asdlc_mcp_app/view.html");

const { outputFiles } = await build({
  entryPoints: [at("src/main.ts")],
  bundle: true,
  format: "esm",
  platform: "browser",
  target: "es2024",
  charset: "ascii",
  minify: true,
  legalComments: "none",
  write: false,
});
const script = outputFiles[0]!.text.trim();
const styles = (await readFile(at("src/style.css"), "utf8")).trim();
// A replacement given as a string would have its `$&` read as a pattern.
const view = (await readFile(at("index.html"), "utf8"))
  .replace("/* styles */", () => styles)
  .replace("/* script */", () => script);

if (!process.argv.includes("--check")) {
  await writeFile(VIEW, view);
} else if ((await readFile(VIEW, "utf8")) !== view) {
  console.error("view.html is not what view/ builds. Run `npm run build` in view/.");
  process.exitCode = 1;
}
