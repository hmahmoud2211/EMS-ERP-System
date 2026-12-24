import { normalDecimal } from '@/components';
import { isZeroDecimal, plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { SupplierQuotationRead } from '../api/purchasingApi';
import type { QuotationValues } from '../schemas/quotationSchema';
import { numberText } from './supplierValues';

/** What the API may refuse, apart from the lines (`quotationField`). */
export const QUOTATION_FIELDS = [
  ...(['reference', 'received_on', 'valid_until', 'currency_code', 'delivery_cost'] as const),
  ...(['lead_time_days', 'payment_terms_days', 'notes', 'prices'] as const),
];

/** A new quotation, with nothing quoted yet. */
export const emptyQuotation = (receivedOn: string, currency: string): QuotationValues => ({
  reference: '',
  received_on: receivedOn,
  valid_until: null,
  currency_code: currency,
  delivery_cost: '',
  lead_time_days: '',
  payment_terms_days: '',
  notes: '',
  prices: {},
  line_notes: {},
});

export const toQuotationValues = (quotation: SupplierQuotationRead): QuotationValues => ({
  reference: quotation.reference ?? '',
  received_on: quotation.received_on,
  valid_until: quotation.valid_until,
  currency_code: quotation.currency_code,
  delivery_cost: isZeroDecimal(quotation.delivery_cost)
    ? ''
    : plainDecimal(quotation.delivery_cost),
  lead_time_days: numberText(quotation.lead_time_days),
  payment_terms_days: numberText(quotation.payment_terms_days),
  notes: quotation.notes ?? '',
  prices: Object.fromEntries(
    quotation.lines.map((line) => [line.rfq_line_id, plainDecimal(line.unit_price)]),
  ),
  line_notes: Object.fromEntries(
    quotation.lines.map((line) => [line.rfq_line_id, line.note ?? '']),
  ),
});

/** The lines with a price, in the order that they are sent. */
export const quotedLines = ({ prices }: QuotationValues): string[] =>
  Object.keys(prices).filter((lineId) => prices[lineId]?.trim());

export const toQuotationBody = (values: QuotationValues) => ({
  reference: orNull(values.reference),
  received_on: values.received_on ?? '',
  valid_until: values.valid_until,
  currency_code: values.currency_code,
  delivery_cost: values.delivery_cost.trim() === '' ? '0' : normalDecimal(values.delivery_cost),
  lead_time_days: toWholeNumber(values.lead_time_days),
  payment_terms_days: toWholeNumber(values.payment_terms_days),
  notes: orNull(values.notes),
  lines: quotedLines(values).map((lineId) => ({
    rfq_line_id: lineId,
    unit_price: normalDecimal(values.prices[lineId] ?? ''),
    note: orNull(values.line_notes[lineId] ?? ''),
  })),
});
export type QuotationBody = ReturnType<typeof toQuotationBody>;

const LINE = /^lines\.(\d+)\.([a-z_]+)$/;

/** The form's field for one that the API names by a line's place in what was sent. */
export const quotationField =
  ({ lines }: QuotationBody) =>
  (name: string): string => {
    const [, index = '', field] = LINE.exec(name) ?? [];
    const line = index === '' ? undefined : lines[Number(index)];
    if (!line) return name === 'lines' ? 'prices' : name;
    return `${field === 'note' ? 'line_notes' : 'prices'}.${line.rfq_line_id}`;
  };
