import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  ComparedQuotation,
  PurchaseRequestRead,
  QuotationComparison,
  RfqRead,
  SupplierQuotationRead,
} from '../api/purchasingApi';
import { AT, DELTA, DEPARTMENT, ME, METRE, NILE, ok, SENSOR } from './procurementFixtures';

const ENTRY = { version: 1, created_at: AT, updated_at: AT };

export const request = (overrides: Partial<PurchaseRequestRead> = {}): PurchaseRequestRead => ({
  ...ENTRY,
  id: 'pq-1',
  number: 'PR-00001',
  title: 'Pump station sensors',
  origin: 'department',
  department: DEPARTMENT,
  warehouse: null,
  source: null,
  requested_by: ME,
  needed_by: '2027-01-15',
  estimated_total: null,
  status: 'draft',
  budget_check: null,
  reason: null,
  currency_code: 'EGP',
  lines: [
    {
      id: 'pl-1',
      product: SENSOR,
      description: null,
      unit: SENSOR.unit,
      quantity: '4.0000',
      estimated_unit_price: '120.0000',
      note: null,
    },
    {
      id: 'pl-2',
      product: null,
      description: 'Shielded cable',
      unit: METRE,
      quantity: '50.5000',
      estimated_unit_price: null,
      note: null,
    },
  ],
  submitted_at: null,
  approved_at: null,
  cancelled_at: null,
  cancel_reason: null,
  approval: null,
  can_manage: true,
  ...overrides,
});
export const APPROVED = request({ status: 'approved', approved_at: AT });

export const RFQ_LINES = request().lines.map(({ estimated_unit_price: _, ...line }) => ({
  ...line,
  id: line.id.replace('pl', 'rl'),
  request_line_id: line.id,
}));
const asked = (id: string, supplier: typeof NILE) => ({
  id,
  supplier,
  contact: null,
  response: 'waiting' as const,
  quotation_id: null,
  declined_at: null,
  decline_note: null,
});
export const rfq = (overrides: Partial<RfqRead> = {}): RfqRead => ({
  ...ENTRY,
  id: 'rq-1',
  number: 'RFQ-00001',
  title: 'Pump station sensors',
  purchase_request: {
    id: 'pq-1',
    number: 'PR-00001',
    title: 'Pump station sensors',
    status: 'approved',
  },
  respond_by: '2027-01-05',
  status: 'sent',
  supplier_count: 2,
  quotation_count: 1,
  notes: null,
  lines: RFQ_LINES,
  suppliers: [
    { ...asked('as-1', NILE), response: 'quoted', quotation_id: 'q-1' },
    asked('as-2', DELTA),
  ],
  sent_at: AT,
  closed_at: null,
  cancelled_at: null,
  cancel_reason: null,
  selection: null,
  can_manage: true,
  can_view_prices: true,
  can_select: true,
  ...overrides,
});

export const QUOTATION: SupplierQuotationRead = {
  ...ENTRY,
  id: 'q-1',
  rfq_id: 'rq-1',
  supplier: NILE,
  reference: 'NC-77',
  received_on: '2026-12-22',
  valid_until: null,
  total: { amount: '1010.0000', currency: 'EGP' },
  currency_code: 'EGP',
  delivery_cost: '10.0000',
  lines_total: '1000.0000',
  lead_time_days: 7,
  payment_terms_days: null,
  notes: null,
  lines: [
    { rfq_line_id: 'rl-1', unit_price: '250.0000', amount: '1000.0000', note: 'Synthetic make' },
  ],
};

export const offer = (overrides: Partial<ComparedQuotation> = {}): ComparedQuotation => ({
  ...ENTRY,
  id: 'q-1',
  rfq_id: 'rq-1',
  supplier: NILE,
  reference: null,
  received_on: '2026-12-22',
  valid_until: null,
  total: { amount: '1200.0000', currency: 'EGP' },
  lines: [
    {
      rfq_line_id: 'rl-1',
      unit_price: '200.0000',
      amount: '800.0000',
      note: null,
      compared_amount: '800.0000',
      is_lowest: false,
    },
    {
      rfq_line_id: 'rl-2',
      unit_price: '8.0000',
      amount: '404.0000',
      note: null,
      compared_amount: '404.0000',
      is_lowest: true,
    },
  ],
  delivery_cost: '0.0000',
  compared_total: '1200.0000',
  is_complete: true,
  is_lowest: false,
  is_late: false,
  is_expired: false,
  lead_time_days: 7,
  payment_terms_days: 30,
  notes: null,
  approval_status: 'approved',
  performance: '4.3',
  ...overrides,
});
/** Lower than the other, in dollars. */
export const LOWEST = offer({
  id: 'q-2',
  supplier: DELTA,
  total: { amount: '20.0000', currency: 'USD' },
  compared_total: '1000.0000',
  is_lowest: true,
  approval_status: 'unreviewed',
  performance: null,
});
export const comparison = (overrides: Partial<QuotationComparison> = {}): QuotationComparison => ({
  rfq_id: 'rq-1',
  version: 5,
  status: 'sent',
  compared_on: '2026-12-24',
  currency_code: 'EGP',
  currencies_without_rate: [],
  lines: RFQ_LINES,
  quotations: [offer(), LOWEST],
  suppliers: rfq().suppliers,
  selection: null,
  selection_reason: null,
  ...overrides,
});

export const PURCHASING_ROUTES: Record<string, MockAnswer> = {
  'get /purchase-requests': page([request()]),
  'get /purchase-requests/pq-1': ok(request()),
  'get /rfqs': page([rfq()]),
  'get /rfqs/rq-1': ok(rfq()),
  'get /rfqs/rq-1/comparison': ok(comparison()),
  'get /supplier-quotations/q-1': ok(QUOTATION),
};
