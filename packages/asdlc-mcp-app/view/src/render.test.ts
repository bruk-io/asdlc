import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { JSDOM } from "jsdom";
import { render, type Span, type Target } from "./render.ts";

const KINDS = [
  "frontmatter",
  "requirement-heading",
  "question-heading",
  "concern-heading",
  "step-heading",
  "property",
  "requirement",
  "question",
  "concern",
  "step",
  "intent",
  "task",
  "file",
  "pull-request",
];

/** Say where `words` are in `text`, counting characters as Python does. */
function span(text: string, words: string, kind: string, target?: Target): Span {
  const start = [...text.slice(0, text.indexOf(words))].length;
  return { start, end: start + [...words].length, kind, target: target ?? null };
}

function draw(text: string, spans: Span[] = [], follow = (_: Target) => {}) {
  const { window } = new JSDOM("", { runScripts: "dangerously" });
  const article = render({ text, spans }, window.document, follow);
  window.document.body.append(article);
  return { window, article };
}

const html = (text: string, spans: Span[] = []) => draw(text, spans).article.innerHTML;

for (const kind of KINDS) {
  test(`${kind} has a class of its own, and a look`, () => {
    const text = "one, two";
    const { article } = draw(text, [span(text, "one", kind)]);
    const marked = article.querySelectorAll(`.${kind}`);
    assert.deepEqual([...marked].map((each) => each.textContent), ["one"]);
    assert.equal(article.textContent, text);
    const styles = readFileSync(new URL("style.css", import.meta.url), "utf8");
    assert.match(styles, new RegExp(`\\.${kind}(?![\\w-])[^}]*\\{`));
  });
}

test("what a document holds is text, and nothing in it runs or loads", () => {
  const written = [
    "<script>window.ran = 1</script>",
    '<img src="x" onerror="window.ran = 1">',
    '<button onclick="window.ran = 1">Accept and merge</button>',
    "![a picture](https://example.invalid/a.png)",
    "[a link](javascript:window.ran=1)",
    "<https://example.invalid/>",
  ];
  const inline = written.map((each) => `Before ${each} after`);
  const { window, article } = draw([...written, ...inline].join("\n\n"));
  for (const each of [...written, ...inline]) {
    assert.ok(article.textContent.includes(each), each);
  }
  const tags = new Set([...article.querySelectorAll("*")].map((e) => e.localName));
  assert.deepEqual([...tags].sort(), ["p", "pre"]);
  const attributes = [...article.querySelectorAll("*")].flatMap((e) => [...e.attributes]);
  assert.deepEqual(attributes, []);
  assert.equal("ran" in window, false);
});

test("HTML is shown as it is written, with the Markdown in it", () => {
  const text = "<div>\n  *a* &amp; b\n</div>";
  assert.equal(draw(text).article.textContent, text);
});

test("a span after a character outside the basic plane marks the right text", () => {
  const text = "a 🧭 R1 𝒳 and 🧭R2";
  const spans = ["R1 𝒳", "R2"].map((words) => span(text, words, "requirement"));
  const marked = draw(text, spans).article.querySelectorAll(".requirement");
  assert.deepEqual([...marked].map((each) => each.textContent), ["R1 𝒳", "R2"]);
});

test("Markdown is laid out", () => {
  const cases: [string, string][] = [
    ["### a *b*", "<h3> a <em>b</em></h3>"],
    ["a\n=\n\nb\n-", "<h1>a</h1><h2>b</h2>"],
    ["**a** `` `b` `` \\*", "<p><strong>a</strong> <code>`b`</code> *</p>"],
    ["- a\n  - b\n- c", "<ul><li><p>a</p><ul><li><p>b</p></li></ul></li><li><p>c</p></li></ul>"],
    ["3. a\n3. b", '<ol><li value="3"><p>a</p></li><li value="3"><p>b</p></li></ol>'],
    ["> a\n> b", "<blockquote><p>a\nb</p></blockquote>"],
    ["a  \nb\n\n---", "<p>a<br>\nb</p><hr>"],
    ["```sh\n  a\n\nb\n```", "<pre><small>sh</small>  a\n\nb</pre>"],
    ["```\na", "<pre>a</pre>"],
    ["[a]: b", "<p>[a]: b</p>"],
  ];
  for (const [text, expected] of cases) assert.equal(html(text), expected);

  const table = draw("| a | b |\n|---|---|\n| `c` | d |").article;
  const cells = [...table.querySelectorAll("th, td")];
  assert.deepEqual(
    cells.map((cell) => [cell.localName, cell.textContent.trim()]),
    [["th", "a"], ["th", "b"], ["td", "c"], ["td", "d"]],
  );
});

test("the frontmatter is set as it is written, with the marks in it", () => {
  const top = "---\nkind: task\ndelivers: [R1]\n---";
  const text = `${top}\n# a\n`;
  const spans = [span(text, top, "frontmatter"), span(text, "R1", "requirement")];
  const { article } = draw(text, spans);
  const [pre, title] = article.children;
  assert.equal(pre!.textContent, top);
  assert.equal(pre!.querySelector(".frontmatter .requirement")!.textContent, "R1");
  assert.equal(title!.outerHTML, "<h1> a</h1>");
});

test("a mark goes round the words in a block, and holds the marks inside it", () => {
  const text = "### R1: as `R2` *does*\n- replaces: a.R3\nlater";
  const spans = [
    span(text, "### R1: as `R2` *does*", "requirement-heading"),
    span(text, "R2", "requirement"),
    span(text, "- replaces: a.R3", "property"),
    span(text, "a.R3", "requirement"),
  ];
  const mark = (kind: string, inside: string) =>
    `<span class="mark ${kind}">${inside}</span>`;
  const named = (id: string) => mark("requirement", id);
  const heading = ` R1: as <code>${named("R2")}</code> <em>does</em>`;
  const property = mark("property", `replaces: ${named("a.R3")}`);
  assert.equal(
    html(text, spans),
    `<h3>${mark("requirement-heading", heading)}</h3>` +
      `<ul><li><p>${property}\nlater</p></li></ul>`,
  );
});

test("a mark that covers part of an element and more is drawn in each", () => {
  const text = "a **b c** d";
  const { article } = draw(text, [span(text, "c** d", "file")]);
  const marked = [...article.querySelectorAll(".file")].map((e) => e.textContent);
  assert.deepEqual(marked, ["c", " d"]);
});

test("pressing a link gives its target to the view, and goes nowhere itself", () => {
  const text = "see R1 and #7";
  const heading = { document: "intent/a/spec.md", heading: "R1", url: null };
  const url = "https://example.invalid/pull/7";
  const pull = { document: null, heading: null, url };
  const followed: Target[] = [];
  const spans = [
    span(text, "R1", "requirement", heading),
    span(text, "#7", "pull-request", pull),
  ];
  const { window, article } = draw(text, spans, (target) => followed.push(target));
  const links = [...article.querySelectorAll("a")];
  assert.deepEqual(links.map((link) => link.title), ["intent/a/spec.md R1", url]);
  for (const link of links) {
    const press = new window.MouseEvent("click", { cancelable: true });
    assert.equal(link.dispatchEvent(press), false);
  }
  assert.deepEqual(followed, [heading, pull]);
});
