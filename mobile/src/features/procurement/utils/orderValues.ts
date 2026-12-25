import type { Path } from 'react-hook-form';

import { normalDecimal } from '@/components';
import { isZeroDecimal, plainDecimal } from '@/utils/decimals';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { PurchaseOrderRead } from '../api/orderingApi';
import type { PurchaseRequestLineRead } from '../api/purchasingApi';
import { MAX_REQUEST_LINES } from '../constants/procurement';
import type { OrderLineValues, OrderValues } from '../schemas/orderSchema';
import { numberText } from './supplierValues';

export const emptyOrder = (requestId: string | null): OrderValues => ({
  purchase_request_id: requestId,
  supplier_id: null,
  currency_code: '',
  title: '',
  warehouse_id: null,
  delivery_address: '',
  delivery_terms: '',
  payment_terms_days: '',
  payment_terms_note: '',
  delivery_cost: '',
  notes: '',
  contact_id: '',
  expected_on: null,
  shipping_method: '',
  tracking_reference: '',
  lines: [],
});

/** All that a request needs, to be ordered. An expected price isn't an agreed one, so none is
 * filled in. */
export const linesToOrder = (lines: readonly PurchaseRequestLineRead[]): OrderLineValues[] =>
  lines.map((line) => ({
    request_line_id: line.id,
    decimals: line.unit.decimal_places,
    quantity: plainDecimal(line.quantity),
    unit_price: '',
    expected_on: null,
    note: '',
  }));

/** With what the order leaves out of its request, once that is read. */
export function toOrderValues(
  order: PurchaseOrderRead,
  requested: readonly PurchaseRequestLineRead[] = [],
): OrderValues {
  const lines = order.lines.map((line): OrderLineValues => ({
    request_line_id: line.request_line_id,
    decimals: line.unit.decimal_places,
    quantity: plainDecimal(line.quantity),
    unit_price: line.unit_price === null ? '' : plainDecimal(line.unit_price),
    expected_on: line.expected_on,
    note: line.note ?? '',
  }));
  const ordered = new Set(lines.map((line) => line.request_line_id));
  const others = linesToOrder(requested.filter(({ id }) => !ordered.has(id)));
  const delivery = order.delivery_cost;
  return {
    purchase_request_id: order.purchase_request.id,
    supplier_id: order.supplier.id,
    currency_code: order.total?.currency ?? '',
    title: order.title,
    warehouse_id: order.warehouse?.id ?? null,
    delivery_address: order.delivery_address ?? '',
    delivery_terms: order.delivery_terms ?? '',
    payment_terms_days: numberText(order.payment_terms_days),
    payment_terms_note: order.payment_terms_note ?? '',
    delivery_cost: !delivery || isZeroDecimal(delivery) ? '' : plainDecimal(delivery),
    notes: order.notes ?? '',
    contact_id: order.contact?.id ?? '',
    expected_on: order.expected_on,
    shipping_method: order.shipping_method ?? '',
    tracking_reference: order.tracking_reference ?? '',
    lines: [...lines, ...others.map((line) => ({ ...line, quantity: '' }))],
  };
}

const isOrdered = ({ quantity }: OrderLineValues) => quantity.trim() !== '';

/** `of` goes only with a new one, and `details` are all that may still go once it is approved. */
export const toOrderBody = (values: OrderValues) => ({
  details: {
    contact_id: values.contact_id || null,
    expected_on: values.expected_on,
    shipping_method: orNull(values.shipping_method),
  },
  tracking: { tracking_reference: orNull(values.tracking_reference) },
  changes: {
    title: values.title,
    warehouse_id: values.warehouse_id,
    delivery_address: orNull(values.delivery_address),
    delivery_terms: orNull(values.delivery_terms),
    payment_terms_days: toWholeNumber(values.payment_terms_days),
    payment_terms_note: orNull(values.payment_terms_note),
    delivery_cost: values.delivery_cost.trim() === '' ? '0' : normalDecimal(values.delivery_cost),
    notes: orNull(values.notes),
    lines: values.lines.filter(isOrdered).map((line) => ({
      request_line_id: line.request_line_id,
      quantity: normalDecimal(line.quantity),
      unit_price: normalDecimal(line.unit_price),
      expected_on: line.expected_on,
      note: orNull(line.note),
    })),
  },
  of: {
    purchase_request_id: values.purchase_request_id ?? '',
    supplier_id: values.supplier_id ?? '',
    currency_code: values.currency_code,
  },
  /** Where in the form each line that is sent stands. */
  places: values.lines.flatMap((line, index) => (isOrdered(line) ? [index] : [])),
});
export type OrderBody = ReturnType<typeof toOrderBody>;

/** The API counts only the lines that are sent, and has no field for which one it is. */
export const orderField =
  ({ places }: OrderBody) =>
  (name: string): string =>
    name
      .replace(/^lines\.(\d+)/, (_, at: string) => `lines.${places[Number(at)] ?? at}`)
      .replace(/^(lines\.\d+)\.request_line_id$/, '$1.quantity');

/** The form's fields that the API may name in its errors. */
export const ORDER_API_FIELDS: Path<OrderValues>[] = [
  ...(Object.keys(emptyOrder(null)) as (keyof OrderValues)[]),
  ...Array.from({ length: MAX_REQUEST_LINES }, (_, index) =>
    (['quantity', 'unit_price', 'expected_on', 'note'] as const).map(
      (field) => `lines.${index}.${field}` as const,
    ),
  ).flat(),
];
