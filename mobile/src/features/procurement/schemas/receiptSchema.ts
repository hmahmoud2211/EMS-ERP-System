import type { TFunction } from 'i18next';
import { z } from 'zod';

import type { Schema } from '@/api';
import { compareDecimals, normalDecimal } from '@/components';
import { checkLabels, serialsIn } from '@/features/inventory';
import { requiredChoice } from '@/validation/choices';
import { optionalText } from '@/validation/fields';
import { quantityProblem } from '@/validation/quantities';

import { MAX_LINES, MAX_NOTE, MAX_SERIALS } from '../constants/procurement';

/** What a line is about, with all that its fields depend on. */
export interface ComingItem {
  order_line_id: string;
  name: string;
  unit: { code: string; name_ar: string | null; decimal_places: number };
  tracking: Schema<'Tracking'>;
  product_id: string | null;
  /** It is kept in stock, so it goes into a bin: a service or something described isn't. */
  stocked: boolean;
  /** How much of it is still expected. */
  remaining: string;
}

export const isSerial = (item: ComingItem | null) => item?.tracking === 'serial';

/** Whether anything of a line came: the others stay expected. */
export const hasCome = (line: { quantity: string; serial_numbers: string }) =>
  line.quantity.trim() !== '' || serialsIn(line.serial_numbers).length > 0;

const lineSchema = (t: TFunction) =>
  z
    .object({
      order_line_id: z.string().nullable(),
      item: z.custom<ComingItem>().nullable(),
      quantity: z.string(),
      /** Null for the bin that the whole delivery goes into. */
      location_id: z.string().nullable(),
      location_name: z.string(),
      lot_number: z.string().trim(),
      expires_on: z.string().nullable(),
      /** One on each line. */
      serial_numbers: z.string(),
    })
    .superRefine((line, context) => {
      const wrong = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const { item, quantity } = line;
      if (!hasCome(line)) return;
      if (!item) return wrong('order_line_id', t('validation.choose'));
      const checked = { ...line, way: 'in' as const, free: null };
      const product = { tracking: item.tracking, unit: item.unit };
      checkLabels(t, { ...checked, product }, MAX_SERIALS, wrong);
      if (isSerial(item)) return;
      const problem = quantityProblem(t, quantity, item.unit.decimal_places);
      if (problem) wrong('quantity', problem);
      else if (compareDecimals(normalDecimal(quantity), item.remaining) === 1) {
        wrong('quantity', t('procurement.receipts.onlyLeft', { quantity: item.remaining }));
      }
    });

/** `GoodsReceiptCreate`: what of an order came, and where it is put. */
export const createReceiptSchema = (t: TFunction) =>
  z
    .object({
      received_on: requiredChoice(t),
      warehouse_id: z.string().nullable(),
      /** Where the lines go that name no bin of their own. */
      location_id: z.string().nullable(),
      delivery_note: optionalText(t, 100),
      note: optionalText(t, MAX_NOTE),
      lines: z
        .array(lineSchema(t))
        .max(MAX_LINES)
        .refine((lines) => lines.some(hasCome), t('procurement.receipts.nothing')),
    })
    .superRefine((values, context) => {
      const stocked = values.lines.some((line) => hasCome(line) && line.item?.stocked);
      if (stocked && !values.warehouse_id) {
        const message = t('validation.choose');
        context.addIssue({ code: 'custom', path: ['warehouse_id'], message });
      }
      if (values.location_id) return;
      values.lines.forEach((line, index) => {
        if (!hasCome(line) || !line.item?.stocked || line.location_id) return;
        const path = ['lines', index, 'location_id'];
        context.addIssue({ code: 'custom', path, message: t('validation.choose') });
      });
    });
export type ReceiptValues = z.infer<ReturnType<typeof createReceiptSchema>>;
export type ReceiptLineValues = ReceiptValues['lines'][number];
