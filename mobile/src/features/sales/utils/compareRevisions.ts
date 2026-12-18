import type { LineRead, RevisionRead, SectionRead } from '../api/salesApi';

export type Change = 'same' | 'changed' | 'added' | 'removed';

export interface CompareRow {
  key: string;
  label: string;
  /** Formatted already; null where the earlier revision has none. */
  from: string | null;
  to: string | null;
  change: Change;
}

export interface CompareGroup {
  key: string;
  /** Translated, or a section's own title. */
  title: string;
  rows: CompareRow[];
}

/** How a revision's parts read: given by the screen, in the user's language. */
export interface CompareText {
  money: (amount: string, currency: string) => string;
  day: (value: string | null) => string | null;
  line: (line: LineRead, currency: string) => string;
  labels: Record<CompareLabel, string>;
}

export type CompareLabel =
  | 'totals'
  | 'terms'
  | 'currency'
  | 'subtotal'
  | 'discount'
  | 'tax'
  | 'total'
  | 'validUntil'
  | 'cost'
  | 'margin'
  | 'sectionTotal'
  | 'payment'
  | 'delivery'
  | 'notes';

const keyOf = (text: string) => text.trim().toLowerCase();

function row(key: string, label: string, from: string | null, to: string | null): CompareRow {
  let change: Change = 'same';
  if (from === null && to !== null) change = 'added';
  else if (from !== null && to === null) change = 'removed';
  else if (from !== to) change = 'changed';
  return { key, label, from, to, change };
}

/** Parts found in either revision, in the later one's order then the earlier one's leftovers. */
function pairs<Part>(from: readonly Part[], to: readonly Part[], name: (part: Part) => string) {
  const earlier = new Map(from.map((part) => [keyOf(name(part)), part]));
  const later = new Map(to.map((part) => [keyOf(name(part)), part]));
  const keys = [...later.keys(), ...[...earlier.keys()].filter((key) => !later.has(key))];
  return keys.map((key) => ({ key, from: earlier.get(key), to: later.get(key) }));
}

function sectionGroup(
  key: string,
  [from, to]: [SectionRead | undefined, SectionRead | undefined],
  [a, b]: [RevisionRead, RevisionRead],
  text: CompareText,
): CompareGroup {
  const lines = pairs(from?.lines ?? [], to?.lines ?? [], (line) => line.description);
  return {
    key: `section:${key}`,
    title: (to ?? from)?.title ?? key,
    rows: [
      ...lines.map((pair) =>
        row(
          `line:${pair.key}`,
          (pair.to ?? pair.from)?.description ?? pair.key,
          pair.from ? text.line(pair.from, a.currency_code) : null,
          pair.to ? text.line(pair.to, b.currency_code) : null,
        ),
      ),
      row(
        'subtotal',
        text.labels.sectionTotal,
        from ? text.money(from.subtotal, a.currency_code) : null,
        to ? text.money(to.subtotal, b.currency_code) : null,
      ),
    ],
  };
}

/**
 * Two revisions of a quotation side by side: their totals, then each section with its lines,
 * then their terms. Sections and lines are matched by title and description, as a new revision
 * copies them with new ids; what only one has is added or removed.
 */
export function compareRevisions(a: RevisionRead, b: RevisionRead, text: CompareText) {
  const { labels } = text;
  const money = (revision: RevisionRead, amount: string | null | undefined) =>
    amount === null || amount === undefined ? null : text.money(amount, revision.currency_code);
  const both = (key: string, label: string, pick: (revision: RevisionRead) => string | null) =>
    row(key, label, pick(a), pick(b));
  const totals: CompareGroup = {
    key: 'totals',
    title: labels.totals,
    rows: [
      both('currency', labels.currency, (revision) => revision.currency_code),
      both('subtotal', labels.subtotal, (revision) => money(revision, revision.subtotal)),
      both('discount', labels.discount, (revision) => money(revision, revision.discount_total)),
      both('tax', labels.tax, (revision) => money(revision, revision.tax_total)),
      both('total', labels.total, (revision) => money(revision, revision.total)),
      both('validUntil', labels.validUntil, (revision) => text.day(revision.valid_until)),
      // Present only for whoever sees costs.
      ...(a.cost_total === undefined
        ? []
        : [
            both('cost', labels.cost, (revision) => money(revision, revision.cost_total)),
            both('margin', labels.margin, (revision) => money(revision, revision.margin)),
          ]),
    ],
  };
  const sections = pairs(a.sections, b.sections, (section) => section.title).map((pair) =>
    sectionGroup(pair.key, [pair.from, pair.to], [a, b], text),
  );
  const terms: CompareGroup = {
    key: 'terms',
    title: labels.terms,
    rows: [
      both('payment', labels.payment, (revision) => revision.payment_terms),
      both('delivery', labels.delivery, (revision) => revision.delivery_terms),
      both('notes', labels.notes, (revision) => revision.notes),
    ].filter((each) => each.from !== null || each.to !== null),
  };
  return [totals, ...sections, ...(terms.rows.length > 0 ? [terms] : [])];
}
