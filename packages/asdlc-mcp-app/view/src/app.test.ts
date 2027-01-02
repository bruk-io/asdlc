// The view against a stand-in host, which answers as the server does. What
// `asdlc` printed is in the package's tests/printed, and tests/conftest.py there
// says how it was made.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { InMemoryTransport } from "@modelcontextprotocol/client";
import { App } from "@modelcontextprotocol/ext-apps";
import { AppBridge } from "@modelcontextprotocol/ext-apps/app-bridge";
import { JSDOM } from "jsdom";
import { review } from "./app.ts";

type Row = Record<string, any>;

const printed = (name: string) =>
  JSON.parse(
    readFileSync(new URL(`../../tests/printed/${name}.json`, import.meta.url), "utf8"),
  );
const [WAITING] = printed("branch-list") as Row[];
const ITEM = printed("branch-show") as Row;
const SPEC = printed("document-show") as Row;
const LISTED = printed("document-list") as Row[];
const PLAN = "intent/claims/plan.md";

const ANSWERS: Record<string, Row> = {
  view_items: { items: [WAITING] },
  view_item: { item: ITEM },
  view_documents: { documents: LISTED },
  view_document: { document: SPEC },
};

const given = (data: Row, text = "") => ({
  content: [{ type: "text" as const, text }],
  structuredContent: { repository: "claims", warning: null, ...data },
});
const failed = (text: string) => ({
  content: [{ type: "text" as const, text }],
  isError: true,
});

/** Show the view in a host whose tools answer with `answers`, opened on `opened`. */
async function open(opened: object, answers: Record<string, object> = {}) {
  const { window } = new JSDOM("<main></main>");
  const page = window.document;
  const scrolled: string[] = [];
  window.Element.prototype.scrollIntoView = function () {
    scrolled.push(this.textContent!.trim().split("\n")[0]!);
  };
  const calls: [string, unknown][] = [];
  const links: string[] = [];
  const host = new AppBridge(
    null,
    { name: "stand-in", version: "0" },
    { serverTools: {}, openLinks: {} },
    { hostContext: { displayMode: "inline", availableDisplayModes: ["inline"] } },
  );
  host.oncalltool = async ({ name, arguments: where }) => {
    calls.push([name, where]);
    const answer = answers[name] ?? given(ANSWERS[name]!);
    return answer as ReturnType<typeof given>;
  };
  host.onopenlink = async ({ url }) => {
    links.push(url);
    return {};
  };
  const [near, far] = InMemoryTransport.createLinkedPair();
  const app = new App({ name: "asdlc", version: "0" }, {}, { autoResize: false });
  const connected = review(app, page);
  await host.connect(far);
  await app.connect(near);
  connected();

  const settle = () => new Promise((done) => setTimeout(done, 20));
  const main = page.querySelector("main")!;
  const press = async (text: string) => {
    const all = [...page.querySelectorAll<HTMLElement>("button, a")];
    const found = all.find((each) => each.textContent === text);
    assert.ok(found, `nothing to press says '${text}' in: ${page.body.textContent}`);
    found.click();
    await settle();
  };
  await host.sendToolResult(opened as ReturnType<typeof given>);
  await settle();
  const text = () => main.textContent!;
  return { page, main, text, press, settle, calls, links, scrolled, answers };
}

const onList = (rows: Row[] = [WAITING!]) => given({ items: rows, branch: null });
const onItem = given({ items: [WAITING], branch: "spec/claims" });

test("the list gives each item's kind, title and state, without asking again", async () => {
  const back = { ...WAITING, branch: "plan/b", kind: "plan", title: "Plan: b" };
  const { main, calls } = await open(onList([WAITING!, { ...back, state: "sent back" }]));
  const rows = [...main.querySelectorAll("li")].map((each) => each.textContent!);
  assert.match(rows[0]!, /Spec: a.*waiting.*spec/);
  assert.match(rows[1]!, /Plan: b.*sent back.*plan/);
  assert.deepEqual(calls, []);
});

test("an empty list says so", async () => {
  const { text } = await open(onList([]));
  assert.equal(text(), "No documents wait for you.");
});

test("an item has its text, its change, findings, checks and comments", async () => {
  const { main, text, press, calls } = await open(onList());
  await press("Spec: a");
  const asked = { repository: "claims", branch: "spec/claims" };
  assert.deepEqual(calls, [["view_item", asked]]);
  assert.match(main.querySelector("article")!.textContent!, /shows within 2 seconds/);
  assert.match(text(), /'R' headings must be numbered/);
  assert.match(text(), /no step delivers claims.R9/);
  assert.match(text(), /check: success/);
  assert.match(text(), /slow: not finished/);
  assert.match(text(), /the check 'slow' has not finished/);
  assert.match(text(), /notes.txt/);
  assert.match(text(), /dana.*Why two seconds\?/s);
});

test("a revision shows the lines that changed, and a new document does not", async () => {
  const { main } = await open(onItem);
  const added = [...main.querySelectorAll(".change .added")].map((e) => e.textContent);
  assert.ok(added.includes("+### R9: A claim's step shows within 2 seconds\n"));
  assert.equal(main.querySelectorAll(".change .removed").length, 0);

  const documents = [{ ...ITEM.documents[0], change: null }];
  const item = given({ item: { ...ITEM, documents } });
  const fresh = await open(onItem, { view_item: item });
  assert.equal(fresh.main.querySelector(".change"), null);
  assert.ok(fresh.main.querySelector("article"));
});

test("a tasks item shows every document whole, and goes to one by its title", async () => {
  const documents = [1, 2].map((at) => ({
    path: `intent/claims/tasks/0${at}-x/task.md`,
    title: `task ${at}`,
    text: `# Task: number ${at}\n`,
    spans: [],
    change: null,
  }));
  const item = given({ item: { ...ITEM, kind: "tasks", documents, findings: [] } });
  const { main, press, scrolled, calls } = await open(onItem, { view_item: item });
  const drawn = [...main.querySelectorAll("article")].map((e) => e.textContent!.trim());
  assert.deepEqual(drawn, ["Task: number 1", "Task: number 2"]);
  await press("task 2");
  assert.match(scrolled.at(-1)!, /02-x\/task.md/);
  assert.equal(calls.length, 1);
});

test("a link to another document opens it at its heading, and there is a way back", async () => {
  const text = "See Step 2.\n";
  const target = { document: PLAN, heading: "Step 2", url: null };
  const spans = [{ start: 4, end: 10, kind: "step", target }];
  const plan = {
    path: PLAN,
    text: "### Step 1: one\n\n### Step 2: two\n",
    spans: [
      { start: 0, end: 15, kind: "step-heading", target: null },
      { start: 17, end: 32, kind: "step-heading", target: null },
    ],
  };
  const documents = [{ ...ITEM.documents[0], text, spans }];
  const { main, press, calls, scrolled } = await open(onItem, {
    view_item: given({ item: { ...ITEM, documents } }),
    view_document: given({ document: plan }),
  });
  await press("Step 2");
  assert.deepEqual(calls.at(-1), ["view_document", { repository: "claims", path: PLAN }]);
  assert.match(main.textContent!, /on main.*Step 1: one/s);
  assert.equal(scrolled.at(-1), "Step 2: two");
  await press("Back");
  assert.match(main.textContent!, /See Step 2\./);
  await press("Back");
  assert.match(main.textContent!, /Spec: a/);
  assert.equal(calls.length, 2);
});

test("a link inside an item stays on what the item proposes", async () => {
  const path = ITEM.documents[0].path;
  const target = { document: path, heading: "R1", url: null };
  const text = "### R1: one\n\nAs R1.\n";
  const spans = [
    { start: 0, end: 11, kind: "requirement-heading", target: null },
    { start: 16, end: 18, kind: "requirement", target },
  ];
  const documents = [{ ...ITEM.documents[0], text, spans }];
  const item = given({ item: { ...ITEM, documents } });
  const { press, calls, scrolled } = await open(onItem, { view_item: item });
  await press("R1");
  assert.equal(scrolled.at(-1), "R1: one");
  assert.equal(calls.length, 1);
});

test("the host is asked to open what is on GitHub", async () => {
  const { press, links } = await open(onItem);
  await press("#7");
  await press(PLAN);
  assert.deepEqual(links, [
    "https://example.invalid/pull/7",
    `https://example.invalid/blob/main/${PLAN}`,
  ]);
});

test("any document on main is found from a list and read", async () => {
  const { page, main, press, calls } = await open(onList());
  await press("All documents");
  const find = main.querySelector("input")!;
  find.value = "spec.md";
  find.dispatchEvent(new page.defaultView!.Event("input"));
  const left = [...main.querySelectorAll<HTMLElement>(".rows li")].filter((e) => !e.hidden);
  assert.deepEqual(left.map((each) => each.querySelector("small")!.textContent), ["spec"]);
  left[0]!.querySelector("button")!.click();
  await press("Waiting for you");
  assert.deepEqual(calls.map(([name]) => name), [
    "view_documents",
    "view_document",
    "view_items",
  ]);
});

test("what comes back late is not drawn over where the owner went", async () => {
  const { text, press, main } = await open(onItem);
  await press("All documents");
  main.querySelector<HTMLElement>(".rows button")!.click();
  await press("Back");
  assert.doesNotMatch(text(), /on main/);
});

for (const place of ["item", "items", "documents"]) {
  test(`an error from a tool is shown for ${place}, and it can be tried again`, async () => {
    const words = "Error: GitHub did not give the open pull requests";
    const name = `view_${place}`;
    const { text, press, answers } = await open(onList(), { [name]: failed(words) });
    const ways: Row = { items: "Refresh", item: "Spec: a", documents: "All documents" };
    await press(ways[place]);
    assert.equal(text(), `${words}Try again`);
    delete answers[name];
    await press("Try again");
    assert.doesNotMatch(text(), /Error/);
    assert.match(text(), /claims|Spec: a/);
  });
}

test("a failure to open the review is shown, and it can be tried again", async () => {
  const { text, press } = await open(failed("The program gh was not found"));
  assert.match(text(), /The program gh was not found/);
  await press("Try again");
  assert.match(text(), /Spec: a/);
});

test("a warning is shown with what there is", async () => {
  const warned = given({ document: SPEC, warning: "some are not links" });
  const { page, text, press } = await open(onList(), { view_document: warned });
  await press("All documents");
  page.querySelector<HTMLElement>(".rows button")!.click();
  await new Promise((done) => setTimeout(done, 20));
  assert.match(text(), /some are not links.*R1: one/s);
});

test("what an item says around its documents is text, and nothing in it runs", async () => {
  const bad = "<img src=x onerror=alert(1)><button>Accept</button>";
  const item = {
    ...ITEM,
    title: bad,
    blocked: [bad],
    other_files: [bad],
    checks: [{ name: bad, conclusion: bad }],
    findings: [{ path: bad, rule: bad, message: bad }],
    comments: [{ author: bad, when: 0, text: bad, link: "https://example.invalid/" }],
    documents: [{ ...ITEM.documents[0], change: bad }],
  };
  const { main, text } = await open(onItem, { view_item: given({ item }) });
  assert.equal(main.querySelector("img"), null);
  assert.ok(![...main.querySelectorAll("button")].some((e) => e.textContent === "Accept"));
  assert.ok(text().split(bad).length > 8);
});
