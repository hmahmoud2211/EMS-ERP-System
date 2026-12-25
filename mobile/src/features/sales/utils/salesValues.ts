import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { LineRead, QuotationRead } from '../api/salesApi';
import type { LineValues, QuotationValues } from '../schemas/salesSchemas';

const decimalOrNull = (text: string) => (text.trim() === '' ? null : normalDecimal(text));
/** A position chosen; none leaves a new one last and an old one where it is. */
export const placed = (position: string) => (position === '' ? {} : { position: Number(position) });
const plainOrEmpty = (text: string | null | undefined) => (text ? plainDecimal(text) : '');

export const EMPTY_QUOTATION: QuotationValues = {
  title: '',
  customer_id: null,
  opportunity_id: null,
  contact_id: '',
  currency_code: '',
  owner_user_id: null,
  valid_until: null,
  discount: 'none',
  discount_percent: '',
  discount_amount: '',
  tax_percent: '',
  payment_terms: '',
  delivery_terms: '',
  notes: '',
};

export function toQuotationValues({ revision, ...quotation }: QuotationRead): QuotationValues {
  const discount = revision.discount_percent
    ? 'percent'
    : revision.discount_amount
      ? 'amount'
      : 'none';
  return {
    title: quotation.title,
    customer_id: quotation.customer.id,
    opportunity_id: quotation.opportunity?.id ?? null,
    contact_id: revision.contact?.id ?? '',
    currency_code: revision.currency_code,
    owner_user_id: quotation.owner?.id ?? null,
    valid_until: revision.valid_until,
    discount,
    discount_percent: plainOrEmpty(revision.discount_percent),
    discount_amount: plainOrEmpty(revision.discount_amount),
    tax_percent: plainOrEmpty(revision.tax_percent),
    payment_terms: revision.payment_terms ?? '',
    delivery_terms: revision.delivery_terms ?? '',
    notes: revision.notes ?? '',
  };
}

/** `customer_id` is what only a new one takes: a quotation keeps its customer. */
export const toQuotationBody = (values: QuotationValues) => ({
  customer_id: values.customer_id ?? '',
  fields: {
    title: values.title,
    opportunity_id: values.opportunity_id,
    contact_id: orNull(values.contact_id),
    currency_code: values.currency_code,
    // Nobody chosen leaves it to the API: a new one is then its author's.
    ...(values.owner_user_id === null ? {} : { owner_user_id: values.owner_user_id }),
    valid_until: values.valid_until,
    discount_percent: values.discount === 'percent' ? normalDecimal(values.discount_percent) : null,
    discount_amount: values.discount === 'amount' ? normalDecimal(values.discount_amount) : null,
    tax_percent: decimalOrNull(values.tax_percent),
    payment_terms: orNull(values.payment_terms),
    delivery_terms: orNull(values.delivery_terms),
    notes: orNull(values.notes),
  },
});
export type QuotationBody = ReturnType<typeof toQuotationBody>;

export const emptyLine = (sectionId: string): LineValues => ({
  section_id: sectionId,
  kind: 'equipment',
  product_id: null,
  description: '',
  unit: '',
  quantity: '',
  unit_price: '',
  unit_cost: '',
  position: '',
});

export const toLineValues = (line: LineRead): LineValues => ({
  section_id: line.section_id,
  kind: line.kind,
  product_id: line.product?.id ?? null,
  description: line.description,
  unit: line.unit,
  quantity: plainDecimal(line.quantity),
  unit_price: plainDecimal(line.unit_price),
  unit_cost: plainOrEmpty(line.unit_cost),
  position: String(line.position),
});

/** What of a line its author may see. */
export interface LineReach {
  costs: boolean;
  catalogue: boolean;
}
/** A cost goes only from whoever sees costs: the API refuses it from anybody else. A product goes
 * only from whoever sees the catalogue; the line keeps the one it has otherwise. */
export const toLineBody = (values: LineValues, { costs, catalogue }: LineReach) => ({
  section_id: values.section_id,
  kind: values.kind,
  ...(catalogue ? { product_id: values.product_id } : {}),
  description: values.description,
  unit: values.unit,
  quantity: normalDecimal(values.quantity),
  unit_price: normalDecimal(values.unit_price),
  ...(costs ? { unit_cost: decimalOrNull(values.unit_cost) } : {}),
  ...placed(values.position),
});
export type LineBody = ReturnType<typeof toLineBody>;
