// Makes elements. Text goes in as text, so nothing a document holds is read as HTML.

export type Child = Node | string | false | null | undefined;

export const make =
  (page: Document) =>
  (tag: string, names: Record<string, string>, ...inside: Child[]): HTMLElement => {
    const made = page.createElement(tag);
    for (const [name, value] of Object.entries(names)) {
      if (value !== "" || name === "open") made.setAttribute(name, value);
    }
    made.append(...inside.filter((each) => each !== false && each != null));
    return made;
  };
