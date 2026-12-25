import type { Path } from 'react-hook-form';

import type { Schema } from '@/api';
import { isZeroDecimal, subtractDecimals } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { GoodsReceiptLineRead, GoodsReceiptRead, ReturnReason } from '../api/orderingApi';
import { MAX_LINES } from '../constants/procurement';
import {
  goesBack,
  isAccepted,
  isCounted,
  type SendingBackKind,
  type SendingBackLine,
  type SendingBackValues,
} from '../schemas/sendingBackSchema';
import { isStocked } from './receiptValues';

const less = (from: string, amount: string) => subtractDecimals(from, amount) ?? from;

/** How much of a line can still be inspected, or sent back. */
export function leftOf(line: GoodsReceiptLineRead, kind: SendingBackKind): string {
  if (kind === 'return') return less(line.quantity, line.returned_quantity);
  return less(less(line.quantity, line.accepted_quantity), line.rejected_quantity);
}
/** Whether anything of a receipt can. */
export const hasLeft = (receipt: GoodsReceiptRead, kind: SendingBackKind) =>
  receipt.lines.some((line) => !isZeroDecimal(leftOf(line, kind)));

/** What is still there, each thing in the bin that it came into. */
export const startSendingBack = (
  receipt: GoodsReceiptRead,
  kind: SendingBackKind,
  name: (line: GoodsReceiptLineRead) => string,
  today: string,
): SendingBackValues => ({
  day: today,
  reason: null,
  note: '',
  warehouse_id: receipt.warehouse?.id ?? null,
  lines: receipt.lines
    .filter((line) => !isZeroDecimal(leftOf(line, kind)))
    .map((line): SendingBackLine => ({
      item: {
        receipt_line_id: line.id,
        name: name(line),
        unit: line.unit,
        serials: line.serial_numbers,
        stocked: isStocked(line.product),
        remaining: leftOf(line, kind),
      },
      accepted: '',
      quantity: '',
      finding: '',
      location_id: line.location?.id ?? null,
      location_name: line.location?.code ?? '',
      serial_numbers: [],
    })),
});

/** Where goods are taken from is said of what goes back only. */
function fromWhere(line: SendingBackLine) {
  const back = !isZeroDecimal(goesBack(line));
  return {
    location_id: back && line.item.stocked ? line.location_id : null,
    serial_numbers: back ? line.serial_numbers : [],
  };
}

export const toInspectionBody = (values: SendingBackValues): Schema<'QualityInspectionCreate'> => ({
  inspected_on: values.day ?? '',
  note: orNull(values.note),
  warehouse_id: values.warehouse_id,
  lines: values.lines.filter(isCounted).map((line) => ({
    receipt_line_id: line.item.receipt_line_id,
    accepted_quantity: isAccepted(line),
    rejected_quantity: goesBack(line),
    finding: orNull(line.finding),
    ...fromWhere(line),
  })),
});

export const toReturnBody = (
  receiptId: string,
  values: SendingBackValues,
): Schema<'PurchaseReturnCreate'> => ({
  goods_receipt_id: receiptId,
  returned_on: values.day ?? '',
  reason: values.reason as ReturnReason,
  note: orNull(values.note),
  warehouse_id: values.warehouse_id,
  lines: values.lines.filter(isCounted).map((line) => ({
    receipt_line_id: line.item.receipt_line_id,
    quantity: goesBack(line),
    ...fromWhere(line),
  })),
});

const RENAMED: Record<string, string> = {
  inspected_on: 'day',
  returned_on: 'day',
  accepted_quantity: 'accepted',
  rejected_quantity: 'quantity',
};

/** The form's field for one that the API names: it counts only the lines that are sent, and
 * each serial number by itself. */
export function sendingBackField(values: SendingBackValues) {
  const places = values.lines.flatMap((line, index) => (isCounted(line) ? [index] : []));
  return (name: string): string => {
    const [, at, field = ''] = /^lines\.(\d+)\.([a-z_]+)/.exec(name) ?? [];
    const place = at === undefined ? undefined : places[Number(at)];
    if (place === undefined) return RENAMED[name] ?? name;
    const shown = RENAMED[field] ?? field;
    const serial = (values.lines[place]?.item.serials.length ?? 0) > 0;
    return `lines.${place}.${shown === 'quantity' && serial ? 'serial_numbers' : shown}`;
  };
}

const LINE_FIELDS = [
  ...(['accepted', 'quantity', 'finding'] as const),
  ...(['location_id', 'serial_numbers'] as const),
];
export const SENDING_BACK_API_FIELDS: Path<SendingBackValues>[] = [
  ...(['day', 'reason', 'note', 'warehouse_id', 'lines'] as const),
  ...Array.from({ length: MAX_LINES }, (_, index) =>
    LINE_FIELDS.map((field) => `lines.${index}.${field}` as const),
  ).flat(),
];
