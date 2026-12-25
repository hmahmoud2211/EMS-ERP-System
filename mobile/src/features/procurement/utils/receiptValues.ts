import type { Path } from 'react-hook-form';

import type { Schema } from '@/api';
import { normalDecimal } from '@/components';
import { serialsIn } from '@/features/inventory';
import { isZeroDecimal, subtractDecimals } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { PurchaseOrderLineRead, PurchaseOrderRead } from '../api/orderingApi';
import { MAX_LINES } from '../constants/procurement';
import {
  type ComingItem,
  hasCome,
  isSerial,
  type ReceiptLineValues,
  type ReceiptValues,
} from '../schemas/receiptSchema';

type NameOf = (line: PurchaseOrderLineRead) => string;

/** What a product is kept as; a service, or something described, is never in stock. */
export const isStocked = (product: { kind: string } | null) =>
  product !== null && product.kind !== 'service';

/** What of an order is still expected. */
export function comingOf(order: PurchaseOrderRead, name: NameOf): ComingItem[] {
  return order.lines
    .map((line) => ({
      order_line_id: line.id,
      name: name(line),
      unit: line.unit,
      tracking: line.product?.tracking ?? ('none' as const),
      product_id: line.product?.id ?? null,
      stocked: isStocked(line.product),
      remaining: subtractDecimals(line.quantity, line.received_quantity) ?? line.quantity,
    }))
    .filter(({ remaining }) => !isZeroDecimal(remaining) && !remaining.startsWith('-'));
}

export const receiptLine = (item: ComingItem | null): ReceiptLineValues => ({
  order_line_id: item?.order_line_id ?? null,
  item,
  quantity: '',
  location_id: null,
  location_name: '',
  lot_number: '',
  expires_on: null,
  serial_numbers: '',
});

/** A line for each thing that is expected, with nothing counted yet: what is really there is
 * written down, not what was ordered. */
export const startReceipt = (
  order: PurchaseOrderRead,
  coming: ComingItem[],
  today: string,
): ReceiptValues => ({
  received_on: today,
  warehouse_id: order.warehouse?.id ?? null,
  location_id: null,
  delivery_note: '',
  note: '',
  lines: coming.map(receiptLine),
});

/** A lot's day goes with a lot only, and a serial number is its own quantity. */
function toLineBody(line: ReceiptLineValues, bin: string | null): Schema<'GoodsReceiptLineWrite'> {
  const { item } = line;
  const serials = isSerial(item) ? serialsIn(line.serial_numbers) : [];
  const lot = item?.tracking === 'lot';
  return {
    order_line_id: line.order_line_id ?? '',
    quantity: isSerial(item) ? String(serials.length) : normalDecimal(line.quantity),
    location_id: item?.stocked ? (line.location_id ?? bin) : null,
    lot_number: lot ? orNull(line.lot_number) : null,
    expires_on: lot ? line.expires_on : null,
    serial_numbers: serials,
  };
}

export const toReceiptBody = (
  orderId: string,
  values: ReceiptValues,
): Schema<'GoodsReceiptCreate'> => ({
  purchase_order_id: orderId,
  warehouse_id: values.warehouse_id,
  received_on: values.received_on ?? '',
  delivery_note: orNull(values.delivery_note),
  note: orNull(values.note),
  lines: values.lines.filter(hasCome).map((line) => toLineBody(line, values.location_id)),
});

/** The API counts only the lines that are sent, and each serial number by itself. */
export function receiptField(values: ReceiptValues) {
  const places = values.lines.flatMap((line, index) => (hasCome(line) ? [index] : []));
  return (name: string): string => {
    const [, at, field = ''] = /^lines\.(\d+)\.([a-z_]+)/.exec(name) ?? [];
    const place = at === undefined ? undefined : places[Number(at)];
    if (place === undefined) return name;
    const serial = isSerial(values.lines[place]?.item ?? null);
    return `lines.${place}.${field === 'quantity' && serial ? 'serial_numbers' : field}`;
  };
}

const LINE_FIELDS = [
  ...(['order_line_id', 'quantity', 'location_id'] as const),
  ...(['lot_number', 'expires_on', 'serial_numbers'] as const),
];
/** The form's fields that the API may name in its errors, once `receiptField` renamed them. */
export const RECEIPT_API_FIELDS: Path<ReceiptValues>[] = [
  ...(['received_on', 'warehouse_id', 'delivery_note', 'note', 'lines'] as const),
  ...Array.from({ length: MAX_LINES }, (_, index) =>
    LINE_FIELDS.map((field) => `lines.${index}.${field}` as const),
  ).flat(),
];
