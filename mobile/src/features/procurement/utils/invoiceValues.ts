import type { Path } from 'react-hook-form';

import type { Schema } from '@/api';
import { normalDecimal } from '@/components';
import { isZeroDecimal, plainDecimal, subtractDecimals } from '@/utils/decimals';
import { orNull } from '@/validation/fields';

import type { ChargeKind } from '../api/invoicesApi';
import type { PurchaseOrderLineRead, PurchaseOrderRead } from '../api/orderingApi';
import { MAX_LINES } from '../constants/procurement';
import type { ChargeValues, InvoiceValues } from '../schemas/invoiceSchema';

export const EMPTY_CHARGE: ChargeValues = { kind: null, amount: '', description: '' };

/** What came of a line and isn't billed yet: what the paper most likely says. */
function toBill(line: PurchaseOrderLineRead): string {
  const rest = subtractDecimals(line.received_quantity, line.billed_quantity) ?? '0';
  return isZeroDecimal(rest) || rest.startsWith('-') ? '' : rest;
}

/** An invoice for an order starts with what came of it, at the order's prices, to be corrected to
 * what the paper says. Null for charges alone. */
export const startInvoice = (order: PurchaseOrderRead | null, today: string): InvoiceValues => ({
  supplier_invoice_no: '',
  supplier_id: order?.supplier.id ?? null,
  currency_code: order?.total?.currency ?? '',
  invoice_date: today,
  due_date: null,
  goods: (order?.lines ?? []).map((line) => ({
    order_line_id: line.id,
    decimals: line.unit.decimal_places,
    quantity: toBill(line),
    unit_price: line.unit_price === null ? '' : plainDecimal(line.unit_price),
  })),
  lines: order ? [] : [EMPTY_CHARGE],
  tax_total: '',
  total: '',
  note: '',
});

const isBilled = ({ quantity }: InvoiceValues['goods'][number]) => quantity.trim() !== '';

export const toInvoiceBody = (
  orderId: string | null,
  values: InvoiceValues,
): Schema<'SupplierInvoiceCreate'> => ({
  supplier_invoice_no: values.supplier_invoice_no,
  // The order says whose it is.
  ...(orderId ? { purchase_order_id: orderId } : { supplier_id: values.supplier_id }),
  invoice_date: values.invoice_date ?? '',
  due_date: values.due_date,
  currency_code: values.currency_code,
  lines: values.goods.filter(isBilled).map((line) => ({
    order_line_id: line.order_line_id,
    quantity: normalDecimal(line.quantity),
    unit_price: normalDecimal(line.unit_price),
  })),
  charges: values.lines.map((charge) => ({
    kind: charge.kind as ChargeKind,
    amount: normalDecimal(charge.amount),
    description: orNull(charge.description),
  })),
  tax_total: normalDecimal(values.tax_total),
  total: normalDecimal(values.total),
  note: orNull(values.note),
});

/** The API calls the goods `lines`, of which it counts only those that are sent, and the form's
 * lines `charges`. */
export function invoiceField(values: InvoiceValues) {
  const places = values.goods.flatMap((line, index) => (isBilled(line) ? [index] : []));
  return (name: string): string => {
    const [part, at, field] = name.split('.');
    if (part === 'charges') return ['lines', at, field].filter(Boolean).join('.');
    if (part !== 'lines') return name;
    if (at === undefined) return values.goods.length > 0 ? 'goods' : 'lines';
    const shown = field === 'order_line_id' ? 'quantity' : field;
    return `goods.${places[Number(at)] ?? at}.${shown}`;
  };
}

const places = Array.from({ length: MAX_LINES }, (_, index) => index);
/** The form's fields that the API may name in its errors, once `invoiceField` renamed them. */
export const INVOICE_API_FIELDS: Path<InvoiceValues>[] = [
  ...(['supplier_invoice_no', 'supplier_id', 'currency_code', 'invoice_date'] as const),
  ...(['due_date', 'goods', 'lines', 'tax_total', 'total', 'note'] as const),
  ...places.flatMap((at) => [`goods.${at}.quantity`, `goods.${at}.unit_price`] as const),
  ...places.flatMap(
    (at) => [`lines.${at}.kind`, `lines.${at}.amount`, `lines.${at}.description`] as const,
  ),
];
