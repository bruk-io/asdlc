// Lays out a document's Markdown as a tree, in which every piece says where in the
// text it was written. What is not known to be Markdown's own punctuation stays in
// the tree, so a reader sees links, images and HTML as they are written.

import { parse, postprocess, preprocess } from "micromark";
import { gfmTable } from "micromark-extension-gfm-table";
import type { Token } from "micromark-util-types";

/** A run of the text, from `start` up to and not with `end`, in UTF-16 units. */
export interface Run {
  start: number;
  end: number;
}

/** An element, with its children. A run with no `tag` is the text itself. */
export interface Node extends Run {
  tag: string;
  block: boolean;
  children: Piece[];
  number?: number; // of an item in a numbered list, as written
}

export type Piece = Node | Run;

/** The elements that hold words, where a line break is part of the text. */
const HOLDS_WORDS: Readonly<Record<string, string>> = {
  paragraph: "p",
  atxHeading: "h1", // the level is read from its marker
  setextHeading: "h1",
  codeFenced: "pre",
  codeIndented: "pre",
  htmlFlow: "pre",
  definition: "p",
  tableHeader: "th",
  tableData: "td",
};
const HOLDS_BLOCKS: Readonly<Record<string, string>> = {
  blockQuote: "blockquote",
  listOrdered: "ol",
  listUnordered: "ul",
  table: "table",
  tableHead: "thead",
  tableBody: "tbody",
  tableRow: "tr",
};
const INLINE: Readonly<Record<string, string>> = {
  strong: "strong",
  emphasis: "em",
  codeText: "code",
  codeFencedFenceInfo: "small",
};
const EMPTY: Readonly<Record<string, string>> = {
  thematicBreak: "hr",
  hardBreakEscape: "br",
  hardBreakTrailing: "br",
};
/** Markdown's own punctuation, which the layout stands for. */
const LEFT_OUT: ReadonlySet<string> = new Set([
  "atxHeadingSequence",
  "blockQuotePrefix",
  "codeFencedFenceSequence",
  "codeTextPadding",
  "codeTextSequence",
  "emphasisSequence",
  "escapeMarker",
  "lineEndingBlank",
  "linePrefix",
  "listItemIndent",
  "setextHeadingLine",
  "strongSequence",
  "tableCellDivider",
  "tableDelimiterRow",
]);

const node = (tag: string, token: Token, block: boolean): Node => ({
  tag,
  block,
  children: [],
  start: token.start.offset,
  end: token.end.offset,
});

/** Lay out `text`, with every place moved on by `from`. */
export function layout(text: string, from = 0): Piece[] {
  const events = postprocess(
    parse({ extensions: [gfmTable()] })
      .document()
      .write(preprocess()(text, undefined, true)),
  );
  const root: Piece[] = [];
  const open: { token: Token; node: Node; words: boolean }[] = [];
  let skipped: Token | undefined;

  const add = (piece: Piece) => (open.at(-1)?.node.children ?? root).push(piece);
  const enter = (token: Token, tag: string, block: boolean, words: boolean) => {
    const entered = node(tag, token, block);
    add(entered);
    open.push({ token, node: entered, words });
    return entered;
  };

  events.forEach(([way, token], index) => {
    if (skipped) {
      if (way === "exit" && token === skipped) skipped = undefined;
      return;
    }
    const { type } = token;
    const top = open.at(-1);
    if (way === "exit") {
      const list = type === "listOrdered" || type === "listUnordered";
      if (list && top?.node.tag === "li") {
        top.node.end = token.end.offset;
        open.pop();
      }
      if (open.at(-1)?.token === token) open.pop();
      return;
    }

    if (type === "listItemPrefix") {
      if (top?.node.tag === "li") {
        top.node.end = token.start.offset;
        open.pop();
      }
      const item = enter(token, "li", true, false);
      const written = text.slice(token.start.offset, token.end.offset);
      if (/^\d/.test(written)) item.number = Number.parseInt(written, 10);
      skipped = token;
    } else if (EMPTY[type]) {
      add(node(EMPTY[type], token, type === "thematicBreak"));
      skipped = token;
    } else if (LEFT_OUT.has(type)) {
      skipped = token;
    } else if (HOLDS_WORDS[type]) {
      const level = enter(token, HOLDS_WORDS[type], true, true);
      if (type === "atxHeading") {
        level.tag = `h${/^#+/.exec(text.slice(token.start.offset))![0].length}`;
      } else if (type === "setextHeading") {
        level.tag = text[token.end.offset - 1] === "-" ? "h2" : "h1";
      }
    } else if (HOLDS_BLOCKS[type]) {
      enter(token, HOLDS_BLOCKS[type], true, false);
    } else if (INLINE[type]) {
      enter(token, INLINE[type], false, true);
    } else if (events[index + 1]?.[1] === token) {
      // A token with nothing inside it: this is where the text is.
      const words = open.some((each) => each.words);
      if (words && !besideAMarker(events, index)) {
        add({ start: token.start.offset, end: token.end.offset });
      }
      skipped = token;
    }
  });

  const move = (piece: Piece) => {
    piece.start += from;
    piece.end += from;
    if ("tag" in piece) piece.children.forEach(move);
  };
  root.forEach(move);
  return root;
}

/** Say whether a line break only parts a fence, or a heading's underline, from text. */
function besideAMarker(
  events: readonly (readonly [string, Token, unknown])[],
  index: number,
): boolean {
  if (events[index]?.[1].type !== "lineEnding") return false;
  const [before, after] = [events[index - 1]?.[1].type, events[index + 2]?.[1].type];
  return (
    before === "codeFencedFence" ||
    after === "codeFencedFence" ||
    after === "setextHeadingLine"
  );
}
