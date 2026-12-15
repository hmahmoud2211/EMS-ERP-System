/** A record that may sit under another of its kind, such as a department or a cost center. */
export interface TreeRecord {
  id: string;
  code: string;
  name_en: string | null;
  name_ar: string | null;
}

export interface TreeRow<Item> {
  item: Item;
  depth: number;
  hasChildren: boolean;
  expanded: boolean;
}

/**
 * The records as an outline, in the list's order: each under its parent, and a collapsed one
 * without what's under it. One whose parent isn't in the list shows at the top.
 */
export function recordTree<Item extends TreeRecord>(
  items: readonly Item[],
  parentOf: (item: Item) => string | null | undefined,
  collapsed: ReadonlySet<string>,
): TreeRow<Item>[] {
  const ids = new Set(items.map((item) => item.id));
  const children = new Map<string | null, Item[]>();
  for (const item of items) {
    const parent = parentOf(item);
    const key = parent && ids.has(parent) ? parent : null;
    children.set(key, [...(children.get(key) ?? []), item]);
  }
  const rows: TreeRow<Item>[] = [];
  const seen = new Set<string>();
  const visit = (item: Item, depth: number) => {
    // A cycle can't be saved (the API refuses it), but never loop on one.
    if (seen.has(item.id)) return;
    seen.add(item.id);
    const below = children.get(item.id) ?? [];
    const expanded = !collapsed.has(item.id);
    rows.push({ item, depth, hasChildren: below.length > 0, expanded });
    if (expanded) for (const child of below) visit(child, depth + 1);
  };
  for (const root of children.get(null) ?? []) visit(root, 0);
  return rows;
}

/** The records whose code or names contain the term, as a flat list. */
export function matchingRecords<Item extends TreeRecord>(
  items: readonly Item[],
  term: string,
): TreeRow<Item>[] {
  const needle = term.trim().toLocaleLowerCase();
  return items
    .filter((item) =>
      [item.code, item.name_en, item.name_ar].some((text) =>
        text?.toLocaleLowerCase().includes(needle),
      ),
    )
    .map((item) => ({ item, depth: 0, hasChildren: false, expanded: false }));
}
