import type { TFunction } from 'i18next';
import { z } from 'zod';

import { normalDecimal } from '@/components';
import { isZeroDecimal, subtractDecimals } from '@/utils/decimals';
import { requiredChoice } from '@/validation/choices';
import { optionalText } from '@/validation/fields';
import { quantityProblem } from '@/validation/quantities';

import { MAX_NOTE } from '../constants/procurement';

/** An inspection accepts goods too; a return only sends them back. */
export type SendingBackKind = 'inspection' | 'return';

/** What came on a line of a receipt, with all that its fields depend on. */
export interface CameItem {
  receipt_line_id: string;
  name: string;
  unit: { code: string; name_ar: string | null; decimal_places: number };
  /** The items that came, for a product told apart by serial numbers. */
  serials: string[];
  /** It was put into a bin, and has to be taken from one. */
  stocked: boolean;
  /** Not inspected yet, or not sent back yet. */
  remaining: string;
}

const isNone = (text: string) => text.trim() === '' || isZeroDecimal(normalDecimal(text));

interface Counted {
  item: CameItem;
  accepted: string;
  quantity: string;
  serial_numbers: string[];
}
/** How much goes back: a serial number is its own quantity. */
export const goesBack = ({ item, quantity, serial_numbers: chosen }: Counted): string => {
  if (item.serials.length > 0) return String(chosen.length);
  return isNone(quantity) ? '0' : normalDecimal(quantity);
};
export const isAccepted = ({ accepted }: Counted) =>
  isNone(accepted) ? '0' : normalDecimal(accepted);
/** Whether anything is said of a line. */
export const isCounted = (line: Counted) =>
  !isZeroDecimal(goesBack(line)) || !isZeroDecimal(isAccepted(line));

const lineSchema = (t: TFunction, kind: SendingBackKind) =>
  z
    .object({
      item: z.custom<CameItem>(),
      accepted: z.string(),
      quantity: z.string(),
      finding: optionalText(t, MAX_NOTE),
      /** Where it is now. */
      location_id: z.string().nullable(),
      location_name: z.string(),
      serial_numbers: z.array(z.string()),
    })
    .superRefine((line, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const { item, accepted, quantity } = line;
      const decimals = item.unit.decimal_places;
      const problems = (['accepted', 'quantity'] as const).map((field) => {
        const text = field === 'accepted' ? accepted : quantity;
        const problem = isNone(text) ? null : quantityProblem(t, text, decimals);
        if (problem) wrong(field, problem);
        return problem;
      });
      if (problems.some(Boolean)) return;
      const back = goesBack(line);
      const rest = subtractDecimals(subtractDecimals(item.remaining, isAccepted(line)) ?? '', back);
      if (rest?.startsWith('-')) {
        const field = isZeroDecimal(back) ? 'accepted' : 'quantity';
        const shown = item.serials.length > 0 && field === 'quantity' ? 'serial_numbers' : field;
        wrong(shown, t('procurement.receipts.onlyThere', { quantity: item.remaining }));
      }
      if (isZeroDecimal(back)) return;
      if (item.stocked && !line.location_id) wrong('location_id', t('validation.choose'));
      if (kind === 'inspection' && line.finding === '') {
        wrong('finding', t('validation.required'));
      }
    });

/** `QualityInspectionCreate` or `PurchaseReturnCreate`: of what came, how much is good, and how
 * much goes back to the supplier. */
export const createSendingBackSchema = (kind: SendingBackKind) => (t: TFunction) =>
  z.object({
    day: requiredChoice(t),
    /** An inspection has none: what it rejects goes back for that. */
    reason: z
      .string()
      .nullable()
      .refine((value) => kind === 'inspection' || Boolean(value), t('validation.choose')),
    note: optionalText(t, MAX_NOTE),
    warehouse_id: z.string().nullable(),
    lines: z
      .array(lineSchema(t, kind))
      .refine((lines) => lines.some(isCounted), t(`procurement.sendingBack.nothing.${kind}`)),
  });
export type SendingBackValues = z.infer<ReturnType<ReturnType<typeof createSendingBackSchema>>>;
export type SendingBackLine = SendingBackValues['lines'][number];
