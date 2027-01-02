// The view: the list of what waits for the owner, one item, the documents on main
// and one of those. It reads them with the tools the server has for it alone.

import { applyDocumentTheme, type App } from "@modelcontextprotocol/ext-apps";
import { make, type Child } from "./make.ts";
import { render, type Shown, type Target } from "./render.ts";

/** A row of `asdlc branch list --json`. */
interface Waiting {
  branch: string;
  kind: string;
  intent: string;
  title: string;
  state: string;
  draft: boolean;
  number: number;
  pull_request: string;
}

/** A document that an item adds or changes. */
interface Proposed extends Shown {
  path: string;
  title: string;
  change: string | null;
}

/** What `asdlc branch show --json` gives. */
interface Item extends Waiting {
  commit: string;
  blocked: string[];
  documents: Proposed[];
  other_files: string[];
  findings: { path: string; rule: string; message: string }[];
  checks: { name: string; conclusion: string | null }[];
  comments: { author: string; when: number; text: string; link: string }[];
}

/** A row of `asdlc document list --json`. */
interface Listed {
  path: string;
  kind: string;
  intent: string;
  task: string | null;
  title: string;
}

/** Where the owner can be. Each is filled by one tool, under one key of its result. */
type Place =
  | { at: "items" }
  | { at: "item"; branch: string }
  | { at: "documents" }
  | { at: "document"; path: string; heading: string | null };

/** A place the owner went to, with what was last read for it. */
interface Visit {
  place: Place;
  data: Record<string, unknown> | null;
  error: string | null;
  scroll: number;
}

type Told = Parameters<NonNullable<App["ontoolresult"]>>[0];

const TOOLS = {
  items: "view_items",
  item: "view_item",
  documents: "view_documents",
  document: "view_document",
} as const;

const words = (told: Told): string =>
  (told.content ?? [])
    .flatMap((part) => (part.type === "text" ? [part.text] : []))
    .join("\n") || "The app gave no answer.";

const visit = (place: Place): Visit => ({ place, data: null, error: null, scroll: 0 });

/** Show the review in `page`. Gives what to call once `app` is connected. */
export function review(app: App, page: Document): () => void {
  const main = page.querySelector("main")!;
  const el = make(page);
  let repository = "";
  let visits: Visit[] = [visit({ at: "items" })];
  const here = () => visits.at(-1)!;

  // Reading. What comes back belongs to the visit it was asked for, and is drawn
  // only if the owner is still there.

  async function read(asked: Visit): Promise<void> {
    asked.data = asked.error = null;
    draw();
    const { at, ...where } = asked.place;
    const { heading: _, ...target } = where as Record<string, unknown>;
    try {
      const told = await app.callServerTool({
        name: TOOLS[at],
        arguments: { repository, ...target },
      });
      const data = told.structuredContent as Record<string, unknown> | undefined;
      if (told.isError || !data?.[at]) asked.error = words(told);
      else take(asked, data);
    } catch (problem) {
      asked.error = problem instanceof Error ? problem.message : String(problem);
    }
    if (asked === here()) draw();
  }

  function take(asked: Visit, data: Record<string, unknown>): void {
    asked.data = data;
    if (typeof data.repository === "string") repository = data.repository;
  }

  // Going from place to place.

  function go(place: Place): void {
    here().scroll = main.scrollTop;
    visits.push(visit(place));
    void read(here());
  }

  function back(): void {
    visits.pop();
    draw();
    main.scrollTop = here().scroll;
  }

  function start(place: Place): void {
    visits = [visit(place)];
    void read(here());
  }

  /** Follow a link: to a document that is shown already, to another, or to GitHub. */
  function follow(target: Target): void {
    if (target.url) return void app.openLink({ url: target.url });
    if (!target.document) return;
    const shown = [...main.querySelectorAll<HTMLElement>("[data-path]")];
    const found = shown.find((each) => each.dataset.path === target.document);
    if (found) reveal(found, target.heading);
    else go({ at: "document", path: target.document, heading: target.heading });
  }

  function reveal(drawn: HTMLElement, heading: string | null): void {
    const marks = drawn.querySelectorAll<HTMLElement>("[class$='-heading']");
    const starts = (each: Element) =>
      each.textContent!.trim().toLowerCase();
    const cited = [...marks].find(
      (each) => heading && starts(each).startsWith(`${heading.toLowerCase()}:`),
    );
    (cited ?? drawn).scrollIntoView({ block: "start" });
  }

  // Drawing.

  const button = (text: string, press: () => void, name = "") => {
    const made = el("button", { class: name, type: "button" }, text);
    made.addEventListener("click", press);
    return made;
  };
  const link = (text: string, url: string) => {
    const made = button(text, () => void app.openLink({ url }), "link out");
    made.title = url;
    return made;
  };

  function bar(): HTMLElement {
    const { place } = here();
    const tab = (text: string, at: "items" | "documents") => {
      const made = button(text, () => start({ at }), "tab");
      if (place.at === at) made.setAttribute("aria-current", "page");
      return made;
    };
    const host = app.getHostContext();
    const full = host?.displayMode === "fullscreen";
    const mode = full ? "inline" : "fullscreen";
    return el(
      "nav",
      {},
      visits.length > 1 && button("Back", back),
      tab("Waiting for you", "items"),
      tab("All documents", "documents"),
      el("span", { class: "space" }, repository),
      button("Refresh", () => void read(here())),
      host?.availableDisplayModes?.includes(mode) &&
        button(
          full ? "Smaller" : "Full screen",
          () => void app.requestDisplayMode({ mode }),
        ),
    );
  }

  function items(found: Waiting[]): Child {
    if (found.length === 0) return el("p", {}, "No documents wait for you.");
    const rows = found.map((item) => {
      const open = button(
        item.title,
        () => go({ at: "item", branch: item.branch }),
        "link",
      );
      const about = `${item.kind} - ${item.intent} - #${item.number}`;
      return el("li", {}, open, state(item), el("small", {}, about));
    });
    return el("ul", { class: "rows" }, ...rows);
  }

  const state = (item: Waiting) =>
    el(
      "span",
      { class: `state ${item.state.replace(" ", "-")}` },
      item.draft ? `${item.state}, draft` : item.state,
    );

  function item(found: Item): Child[] {
    const { documents, findings } = found;
    const paths = documents.map((each) => each.path);
    const wrong = (rows: Item["findings"]) =>
      rows.map((each) => el("li", {}, `${each.path}: ${each.message} (${each.rule})`));
    const elsewhere = findings.filter((each) => !paths.includes(each.path));
    return [
      el("h1", {}, found.title),
      el(
        "p",
        {},
        state(found),
        ` ${found.kind} of ${found.intent}, on ${found.branch} `,
        link(`#${found.number}`, found.pull_request),
      ),
      box("Cannot be merged yet", found.blocked.map((why) => el("li", {}, why))),
      box("Found wrong in other documents", wrong(elsewhere)),
      box("Also changes", found.other_files.map((path) => el("li", {}, path))),
      box(
        "Checks",
        found.checks.map(({ name, conclusion }) =>
          el("li", {}, `${name}: ${conclusion ?? "not finished"}`),
        ),
      ),
      box(
        "Documents",
        documents.length > 1 &&
          documents.map((each) => {
            const to = { document: each.path, heading: null, url: null };
            return el("li", {}, button(each.title, () => follow(to), "link"), each.path);
          }),
      ),
      ...documents.map((each) =>
        el(
          "section",
          { "data-path": each.path },
          el("p", { class: "path" }, each.path),
          box("Found wrong", wrong(findings.filter((one) => one.path === each.path))),
          each.change !== null && changed(each.change),
          render(each, page, follow),
        ),
      ),
      found.comments.length > 0 && el("h2", {}, "Comments"),
      ...found.comments.map((each) =>
        el(
          "section",
          { class: "comment" },
          el(
            "p",
            {},
            `${each.author}, ${new Date(each.when * 1000).toLocaleString()} `,
            link("open", each.link),
          ),
          el("p", { class: "said" }, each.text),
        ),
      ),
    ];
  }

  /** A titled list, or nothing when there is nothing in it. */
  const box = (title: string, rows: HTMLElement[] | false): Child =>
    rows &&
    rows.length > 0 &&
    el("section", { class: "box" }, el("h2", {}, title), el("ul", {}, ...rows));

  function changed(change: string): HTMLElement {
    const kinds: Record<string, string> = { "+": "added", "-": "removed", "@": "place" };
    const lines = change
      .replace(/\n$/, "")
      .split("\n")
      .map((line) => el("span", { class: kinds[line[0] ?? ""] ?? "" }, `${line}\n`));
    const title = el("summary", {}, "What changed from main");
    return el("details", { open: "" }, title, el("pre", { class: "change" }, ...lines));
  }

  function documents(found: Listed[]): Child[] {
    const groups = Map.groupBy(found, (each) => each.intent);
    const drawn = [...groups].map(([intent, rows]) => {
      const list = rows.map((each) => {
        const place: Place = { at: "document", path: each.path, heading: null };
        const open = button(each.title, () => go(place), "link");
        const kind = each.task ? `${each.kind} ${each.task}` : each.kind;
        const row = el("li", {}, open, el("small", {}, kind));
        return { row, text: `${each.path} ${each.title}`.toLowerCase() };
      });
      const title = el("summary", {}, intent);
      const rowsOf = el("ul", { class: "rows" }, ...list.map(({ row }) => row));
      return { group: el("details", {}, title, rowsOf) as HTMLDetailsElement, list };
    });
    const label = "Find a document by its name or title";
    const find = el("input", { type: "search", placeholder: label, "aria-label": label });
    find.addEventListener("input", () => {
      const sought = (find as HTMLInputElement).value.trim().toLowerCase();
      for (const { group, list } of drawn) {
        for (const { row, text } of list) row.hidden = !text.includes(sought);
        group.hidden = list.every(({ row }) => row.hidden);
        group.open = sought !== "";
      }
    });
    return [find, ...drawn.map(({ group }) => group)];
  }

  function document(found: Shown & { path: string }): Child[] {
    const drawn = render(found, page, follow);
    drawn.dataset.path = found.path;
    return [el("p", { class: "path" }, `${found.path}, on main`), drawn];
  }

  function body({ place, data, error }: Visit): Child[] {
    if (error !== null) {
      const again = button("Try again", () => void read(here()));
      return [el("p", { class: "error", role: "alert" }, error), again];
    }
    if (!data) return [el("p", { role: "status" }, "Reading...")];
    const found = data[place.at];
    const warning = data.warning as string | null;
    return [
      warning && el("p", { class: "warning" }, warning),
      ...(place.at === "items"
        ? [items(found as Waiting[])]
        : place.at === "item"
          ? item(found as Item)
          : place.at === "documents"
            ? documents(found as Listed[])
            : document(found as Shown & { path: string })),
    ];
  }

  function draw(): void {
    const now = here();
    const held = body(now).filter((each) => each !== false && each !== null && each !== "");
    page.querySelector("nav")?.remove();
    main.before(bar());
    main.replaceChildren(...(held as HTMLElement[]));
    main.scrollTop = 0;
    const { place } = now;
    if (now.data && place.at === "document" && place.heading) {
      reveal(main.querySelector<HTMLElement>("[data-path]")!, place.heading);
    }
  }

  // What the host says.

  function look(): void {
    const host = app.getHostContext();
    if (host?.theme) applyDocumentTheme(host.theme);
    page.documentElement.dataset.display = host?.displayMode ?? "inline";
    page.querySelector("nav")?.replaceWith(bar());
  }

  /** Claude opened the review: on the list, or on one item with the list behind it. */
  app.ontoolresult = (told) => {
    const list = visit({ at: "items" });
    visits = [list];
    const data = told.structuredContent as Record<string, unknown> | undefined;
    if (told.isError) list.error = words(told);
    else if (!data?.items) return void read(list);
    else take(list, data);
    draw();
    if (typeof data?.branch === "string") go({ at: "item", branch: data.branch });
  };
  app.onhostcontextchanged = look;
  return () => {
    draw();
    look();
  };
}
