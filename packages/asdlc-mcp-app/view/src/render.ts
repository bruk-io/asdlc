// Draws one document. Where its marks and links are, and what each is, comes from
// `asdlc document show --json`: nothing here decides that.

import { layout, type Piece, type Run } from "./markdown.ts";

/** What a link points at: a document and maybe a heading in it, or a page. */
export interface Target {
  document: string | null;
  heading: string | null;
  url: string | null;
}

/** A mark or a link. Its places count characters, as Unicode code points. */
export interface Span {
  start: number;
  end: number;
  kind: string;
  target: Target | null;
}

/** A document, in the part of `asdlc document show --json` that is drawn. */
export interface Shown {
  text: string;
  spans: readonly Span[];
}

export type Follow = (target: Target) => void;

/** Turn places that count code points into places in a string, in UTF-16 units. */
function placed(text: string, spans: readonly Span[]): Span[] {
  const units: number[] = [];
  let at = 0;
  for (const character of text) {
    units.push(at);
    at += character.length;
  }
  units.push(at);
  return spans.map((span) => ({
    ...span,
    start: units[span.start] ?? at,
    end: units[span.end] ?? at,
  }));
}

const meet = (a: Run, b: Run) => a.start < b.end && b.start < a.end;
const holds = (a: Run, b: Run) => a.start <= b.start && b.end <= a.end;

/** Cut runs of text where a span starts or ends, so a span holds each or misses it. */
function cut(pieces: readonly Piece[], spans: readonly Span[]): Piece[] {
  return pieces.flatMap((piece): Piece[] => {
    if ("tag" in piece) return [piece];
    const inside = spans
      .flatMap((span) => [span.start, span.end])
      .filter((at) => piece.start < at && at < piece.end);
    const edges = [...new Set([piece.start, ...inside, piece.end])];
    edges.sort((a, b) => a - b);
    return edges.slice(1).map((end, index) => ({ start: edges[index]!, end }));
  });
}

class Drawing {
  readonly text: string;
  readonly page: Document;
  readonly follow: Follow;

  constructor(text: string, page: Document, follow: Follow) {
    this.text = text;
    this.page = page;
    this.follow = follow;
  }

  /** Draw pieces that stand side by side, with the spans that reach them. */
  draw(pieces: readonly Piece[], spans: readonly Span[]): (Text | HTMLElement)[] {
    const drawn: (Text | HTMLElement)[] = [];
    const rest = cut(pieces, spans);
    while (rest.length > 0) {
      const first = rest[0]!;
      const block = "tag" in first && first.block;
      const outer = block ? -1 : spans.findIndex((span) => holds(span, first));
      if (outer >= 0) {
        const span = spans[outer]!;
        const after = rest.findIndex((piece) => !holds(span, piece));
        const held = rest.splice(0, after < 0 ? rest.length : after);
        const inner = spans.filter((each, at) => at > outer && holds(span, each));
        drawn.push(this.mark(span, this.draw(held, inner)));
      } else {
        rest.shift();
        drawn.push(this.piece(first, spans));
      }
    }
    return drawn;
  }

  private piece(piece: Piece, spans: readonly Span[]): Text | HTMLElement {
    if (!("tag" in piece)) {
      return this.page.createTextNode(this.text.slice(piece.start, piece.end));
    }
    const element = this.page.createElement(piece.tag);
    if (piece.number !== undefined) (element as HTMLLIElement).value = piece.number;
    const reaching = spans.filter((span) => meet(span, piece));
    element.append(...this.draw(piece.children, reaching));
    return element;
  }

  private mark(span: Span, inside: (Text | HTMLElement)[]): HTMLElement {
    const { target } = span;
    const element = this.page.createElement(target ? "a" : "span");
    element.className = `mark ${span.kind}`;
    element.append(...inside);
    if (target) {
      const to = [target.document, target.heading].filter(Boolean).join(" ");
      element.title = target.url ?? to;
      element.setAttribute("href", "#"); // the view follows it, never the browser
      element.addEventListener("click", (event) => {
        event.preventDefault();
        this.follow(target);
      });
    }
    return element;
  }
}

/** Draw a document. `follow` is called with the target of a link that is pressed. */
export function render(shown: Shown, page: Document, follow: Follow): HTMLElement {
  const { text } = shown;
  const spans = placed(text, shown.spans);
  const drawing = new Drawing(text, page, follow);
  const article = page.createElement("article");

  // The frontmatter is no Markdown, so it is set as it is, and the rest laid out.
  const top = spans.find((span) => span.kind === "frontmatter");
  if (top) {
    const pre = page.createElement("pre");
    const within = spans.filter((span) => holds(top, span));
    pre.append(...drawing.draw([{ start: top.start, end: top.end }], within));
    article.append(pre);
  }
  const from = top?.end ?? 0;
  const body = spans.filter((span) => span.start >= from);
  article.append(...drawing.draw(layout(text.slice(from), from), body));
  return article;
}
