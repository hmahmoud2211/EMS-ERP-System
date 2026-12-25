import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { SupplierInvoiceRead } from '../api/invoicesApi';
import type {
  GoodsReceiptRead,
  PurchaseOrderLineRead,
  PurchaseOrderRead,
  PurchaseReturnRead,
} from '../api/orderingApi';
import { AT, BUYER, ME, METRE, NILE, ok, PIECE, SENSOR, STORE } from './procurementFixtures';
import { APPROVED, PURCHASING_ROUTES } from './purchasingFixtures';

const ENTRY = { version: 1, created_at: AT, updated_at: AT };
const EGP = (amount: string) => ({ amount, currency: 'EGP' });

export const BIN = {
  id: 'l-1',
  code: 'A1',
  name_en: 'Bin A1',
  name_ar: null,
  holds_damaged: false,
  warehouse: STORE,
};
export const DRIVE = {
  ...SENSOR,
  id: 'p-2',
  number: 'PRD-00002',
  name_en: 'Pump drive',
  unit: PIECE,
  tracking: 'serial' as const,
};

export const orderLine = (
  overrides: Partial<PurchaseOrderLineRead> = {},
): PurchaseOrderLineRead => ({
  id: 'ol-1',
  request_line_id: 'pl-1',
  product: SENSOR,
  description: null,
  unit: PIECE,
  quantity: '4.0000',
  received_quantity: '0.0000',
  billed_quantity: '0.0000',
  expected_on: null,
  note: null,
  unit_price: '250.0000',
  amount: '1000.0000',
  quoted_unit_price: null,
  ...overrides,
});
export const CABLE_LINE = orderLine({
  id: 'ol-2',
  request_line_id: 'pl-2',
  product: null,
  description: 'Shielded cable',
  unit: METRE,
  quantity: '50.5000',
  unit_price: '8.0000',
  amount: '404.0000',
});
export const DRIVE_LINE = orderLine({
  id: 'ol-3',
  request_line_id: 'pl-3',
  product: DRIVE,
  quantity: '2.0000',
});

export const order = (overrides: Partial<PurchaseOrderRead> = {}): PurchaseOrderRead => ({
  ...ENTRY,
  id: 'po-1',
  number: 'PO-00001',
  title: 'Pump station sensors',
  supplier: NILE,
  purchase_request: {
    id: 'pq-1',
    number: 'PR-00001',
    title: 'Pump station sensors',
    status: 'approved',
  },
  status: 'sent',
  revision_no: 1,
  expected_on: '2027-01-20',
  total: EGP('1404.0000'),
  quotation_id: null,
  price_basis: 'unquoted',
  made_by: ME,
  contact: null,
  warehouse: STORE,
  delivery_address: null,
  delivery_terms: null,
  shipping_method: null,
  tracking_reference: null,
  payment_terms_days: 30,
  payment_terms_note: null,
  notes: null,
  lines: [orderLine(), CABLE_LINE],
  delivery_cost: '0.0000',
  lines_total: '1404.0000',
  committed: EGP('1404.0000'),
  revisions: [],
  submitted_at: AT,
  approved_at: AT,
  approved_by: BUYER,
  sent_at: AT,
  closed_at: null,
  close_reason: null,
  cancelled_at: null,
  cancel_reason: null,
  approval: null,
  can_manage: true,
  can_view_prices: true,
  ...overrides,
});

export const RECEIVED_ORDER = {
  id: 'po-1',
  number: 'PO-00001',
  title: 'Pump station sensors',
  status: 'partially_received' as const,
};
const CAME = {
  accepted_quantity: '0.0000',
  rejected_quantity: '0.0000',
  returned_quantity: '0.0000',
  unit_cost: null,
  landed_cost: null,
  lot_number: null,
};
export const receipt = (overrides: Partial<GoodsReceiptRead> = {}): GoodsReceiptRead => ({
  id: 'gr-1',
  number: 'GR-00001',
  purchase_order: RECEIVED_ORDER,
  supplier: NILE,
  warehouse: STORE,
  received_on: '2026-12-23',
  delivery_note: 'DN-5',
  created_at: AT,
  received_by: BUYER,
  note: null,
  stock_operation_id: 'op-1',
  lines: [
    {
      ...CAME,
      id: 'gl-1',
      order_line_id: 'ol-1',
      product: SENSOR,
      description: null,
      unit: PIECE,
      quantity: '4.0000',
      location: BIN,
      serial_numbers: [],
    },
    {
      ...CAME,
      id: 'gl-2',
      order_line_id: 'ol-3',
      product: DRIVE,
      description: null,
      unit: PIECE,
      quantity: '2.0000',
      location: BIN,
      serial_numbers: ['SYN-1', 'SYN-2'],
    },
  ],
  inspections: [],
  can_view_prices: true,
  ...overrides,
});

export const RETURN: PurchaseReturnRead = {
  id: 'rt-1',
  number: 'RET-00001',
  goods_receipt: { id: 'gr-1', number: 'GR-00001' },
  purchase_order: RECEIVED_ORDER,
  supplier: NILE,
  returned_on: '2026-12-24',
  reason: 'damaged',
  created_at: AT,
  returned_by: BUYER,
  note: null,
  warehouse: STORE,
  quality_inspection_id: null,
  stock_operation_id: 'op-2',
  lines: [
    {
      id: 'tl-1',
      receipt_line_id: 'gl-2',
      product: DRIVE,
      description: null,
      unit: PIECE,
      quantity: '1.0000',
      location: BIN,
      serial_numbers: ['SYN-2'],
      lot_number: null,
    },
  ],
};

export const invoice = (overrides: Partial<SupplierInvoiceRead> = {}): SupplierInvoiceRead => ({
  ...ENTRY,
  id: 'si-1',
  number: 'SI-00001',
  supplier_invoice_no: 'NC-2026-9',
  supplier: NILE,
  purchase_order: RECEIVED_ORDER,
  invoice_date: '2026-12-23',
  due_date: '2027-01-22',
  total: EGP('1254.0000'),
  status: 'matched',
  lines: [
    {
      id: 'il-1',
      order_line_id: 'ol-1',
      product: SENSOR,
      description: null,
      unit: PIECE,
      quantity: '4.0000',
      unit_price: '260.0000',
      amount: '1040.0000',
      ordered_unit_price: '250.0000',
      received_quantity: '3.0000',
    },
  ],
  charges: [{ id: 'ic-1', kind: 'delivery', description: 'Lorry', amount: '60.0000' }],
  lines_total: '1100.0000',
  tax_total: '154.0000',
  rounding: '0.0000',
  problems: [],
  landed_cost: null,
  note: null,
  entered_by: BUYER,
  decided_by: null,
  decided_at: null,
  decision_note: null,
  cancelled_at: null,
  cancel_reason: null,
  can_manage: true,
  can_decide: false,
  ...overrides,
});

/** The module's API as it is once an order was sent. */
export const DELIVERY_ROUTES: Record<string, MockAnswer> = {
  ...PURCHASING_ROUTES,
  'get /purchase-requests/pq-1': ok(APPROVED),
  'get /purchase-orders': page([order()]),
  'get /purchase-orders/po-1': ok(order()),
  'get /goods-receipts': page([receipt()]),
  'get /goods-receipts/gr-1': ok(receipt()),
  'get /purchase-returns': page([]),
  'get /purchase-returns/rt-1': ok(RETURN),
  'get /supplier-invoices': page([invoice()]),
  'get /supplier-invoices/si-1': ok(invoice()),
  'get /storage-locations': page([{ ...ENTRY, ...BIN }]),
};
