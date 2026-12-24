import type { Path } from 'react-hook-form';

import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { PurchaseRequestRead, RfqRead } from '../api/purchasingApi';
import { MAX_REQUEST_LINES } from '../constants/procurement';
import type {
  PurchaseRequestValues,
  RequestLineValues,
  RfqValues,
} from '../schemas/requestSchemas';

export const emptyRequestLine = (kind: RequestLineValues['kind']): RequestLineValues => ({
  kind,
  product_id: null,
  product: null,
  description: '',
  unit_id: null,
  unit: null,
  quantity: '',
  estimated_unit_price: '',
  note: '',
});

/** Whoever doesn't see the catalogue describes what they need. */
export const emptyPurchaseRequest = (kind: RequestLineValues['kind']): PurchaseRequestValues => ({
  title: '',
  origin: 'department',
  department_id: null,
  warehouse_id: null,
  needed_by: null,
  currency_code: '',
  reason: '',
  lines: [emptyRequestLine(kind)],
});

export const toPurchaseRequestValues = (request: PurchaseRequestRead): PurchaseRequestValues => ({
  title: request.title,
  origin: null,
  department_id: null,
  warehouse_id: null,
  needed_by: request.needed_by,
  currency_code: request.currency_code,
  reason: request.reason ?? '',
  lines: request.lines.map((line) => ({
    kind: line.product ? 'product' : 'described',
    product_id: line.product?.id ?? null,
    product: line.product,
    description: line.description ?? '',
    unit_id: line.product ? null : line.unit.id,
    unit: line.product ? null : line.unit,
    quantity: plainDecimal(line.quantity),
    estimated_unit_price:
      line.estimated_unit_price === null ? '' : plainDecimal(line.estimated_unit_price),
    note: line.note ?? '',
  })),
});

/** What a line was before it became the other kind isn't sent. */
function toLineBody({ kind, ...line }: RequestLineValues) {
  const price = line.estimated_unit_price.trim();
  return {
    ...(kind === 'product'
      ? { product_id: line.product_id }
      : { description: orNull(line.description), unit_id: line.unit_id }),
    quantity: normalDecimal(line.quantity),
    estimated_unit_price: price === '' ? null : normalDecimal(price),
    note: orNull(line.note),
  };
}

/** `of` goes only with a new one. */
export const toPurchaseRequestBody = (values: PurchaseRequestValues) => ({
  changes: {
    title: values.title,
    needed_by: values.needed_by,
    currency_code: values.currency_code,
    reason: orNull(values.reason),
    lines: values.lines.map(toLineBody),
  },
  of:
    values.origin === 'warehouse'
      ? { warehouse_id: values.warehouse_id }
      : { department_id: values.department_id },
});
export type PurchaseRequestBody = ReturnType<typeof toPurchaseRequestBody>;

const LINE_FIELDS = [
  ...(['product_id', 'description', 'unit_id'] as const),
  ...(['quantity', 'estimated_unit_price', 'note'] as const),
];
/** The form's fields that the API may name in its errors. */
export const REQUEST_API_FIELDS: Path<PurchaseRequestValues>[] = [
  ...(['title', 'department_id', 'warehouse_id', 'needed_by'] as const),
  ...(['currency_code', 'reason', 'lines'] as const),
  ...Array.from({ length: MAX_REQUEST_LINES }, (_, index) =>
    LINE_FIELDS.map((field) => `lines.${index}.${field}` as const),
  ).flat(),
];

export const toRfqValues = (rfq: RfqRead): RfqValues => ({
  purchase_request_id: rfq.purchase_request.id,
  title: rfq.title,
  respond_by: rfq.respond_by,
  notes: rfq.notes ?? '',
  request_line_ids: rfq.lines.map((line) => line.request_line_id),
  suppliers: [],
});

/** Once it is sent, `day` is all that may still go. */
export const toRfqBody = (values: RfqValues) => ({
  day: { respond_by: values.respond_by },
  changes: {
    title: values.title,
    notes: orNull(values.notes),
    request_line_ids: values.request_line_ids,
  },
  of: {
    purchase_request_id: values.purchase_request_id ?? '',
    suppliers: values.suppliers.map(({ id }) => ({ supplier_id: id })),
  },
});
export type RfqBody = ReturnType<typeof toRfqBody>;
