import type { SyncEntry } from '@/offline';
import { compareDecimals } from '@/components';

import type { CountedLine, CountLine } from '../api/stockControlApi';

/** What was counted here, for the screen to show until the API has it. */
export interface CountedHere {
  quantity: string;
  at: string;
}

/** A line of a count as this device knows it. */
export interface ShownCountLine {
  line: CountLine;
  /** Null until somebody counted it. */
  quantity: string | null;
  /** `waiting` is only on this device so far, and `refused` wasn't accepted. */
  state: 'sent' | 'waiting' | 'refused';
}

/** The place that a line is about: one product in one bin, of one lot or as one item. It tells the
 * changes of one count apart. */
export const placeOf = (line: CountLine): string =>
  [line.product.id, line.location.id, line.lot_number ?? '', line.serial_number ?? ''].join('|');

export const toCounted = (line: CountLine, counted: CountedHere): CountedLine => ({
  product_id: line.product.id,
  location_id: line.location.id,
  lot_number: line.lot_number,
  serial_number: line.serial_number,
  counted_quantity: counted.quantity,
  counted_at: counted.at,
});

/** A count's lines with what this device hasn't sent yet. Somebody else may have counted a place
 * later: whoever looked last is right, as for the API (D-165). */
export function withKept(
  lines: readonly CountLine[],
  kept: ReadonlyMap<string, SyncEntry>,
): ShownCountLine[] {
  return lines.map((line) => {
    const entry = kept.get(placeOf(line));
    const here = entry?.shown as CountedHere | undefined;
    if (!entry || !here || (line.counted_at && Date.parse(line.counted_at) > Date.parse(here.at))) {
      return { line, quantity: line.counted_quantity, state: 'sent' };
    }
    if (entry.state === 'waiting') return { line, quantity: here.quantity, state: 'waiting' };
    return { line, quantity: line.counted_quantity, state: 'refused' };
  });
}

/** Whether what was counted isn't what the ledger said, once the count shows that. */
export const differs = ({ line }: ShownCountLine): boolean =>
  line.counted_quantity !== null &&
  line.expected_quantity !== null &&
  compareDecimals(line.counted_quantity, line.expected_quantity) !== 0;

export const COUNT_VIEWS = ['to_count', 'counted', 'differs'] as const;
export type CountView = (typeof COUNT_VIEWS)[number];

const IN_VIEW: Record<CountView, (shown: ShownCountLine) => boolean> = {
  to_count: ({ quantity }) => quantity === null,
  counted: ({ quantity }) => quantity !== null,
  differs,
};

const wordsOf = ({ product, location, lot_number: lot, serial_number: serial }: CountLine) =>
  [product.name_en, product.name_ar, product.number, product.barcode, location.code, lot, serial]
    .filter(Boolean)
    .join('\n')
    .toLocaleLowerCase();

/** The lines of a view that have `term` on them somewhere: found on the device, as counting goes on
 * without a network. */
export function linesIn(
  lines: readonly ShownCountLine[],
  view: CountView | null,
  term: string,
): ShownCountLine[] {
  const wanted = term.toLocaleLowerCase();
  return lines.filter(
    (shown) => (view === null || IN_VIEW[view](shown)) && wordsOf(shown.line).includes(wanted),
  );
}

/** The lines that a scanned code is on: the product's barcode, or the label of a lot or an item. */
export const linesWith = (lines: readonly ShownCountLine[], code: string): ShownCountLine[] =>
  lines.filter(({ line }) =>
    [line.serial_number, line.lot_number, line.product.barcode].includes(code),
  );
