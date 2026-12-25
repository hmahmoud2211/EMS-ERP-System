import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  LineRead,
  QuotationListItem,
  QuotationRead,
  RevisionRead,
  RevisionSummary,
  SectionRead,
} from '../api/salesApi';

// A synthetic quotation of a synthetic company (Rule §25), read in Cairo on 19 December 2026.
export const NOW = new Date('2026-12-19T09:00:00Z');
const STAMPS = { created_at: '2026-12-15T08:00:00Z', updated_at: '2026-12-15T08:00:00Z' };

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const added = (data: unknown): MockAnswer => ({ status: 201, data });

export const SARA = { id: 'u-sara', email: 'sara@example.test', display_name: 'Sara (synthetic)' };
const WATER = {
  id: 'c-1',
  number: 'CUS-00001',
  kind: 'company' as const,
  name_en: 'Delta Water',
  name_ar: 'مياه الدلتا',
};

const MODULES = ['sales', 'crm', 'approvals', 'employees', 'settings', 'contracts', 'inventory'];

/** Over the organization's quotations, with their costs. */
export const MANAGER: Record<string, string> = {
  'sales.view': 'organization',
  'sales.create': 'organization',
  'sales.update': 'organization',
  'sales.delete': 'organization',
  'sales.quotations.cost_view': 'organization',
  'crm.view': 'organization',
  'approvals.requests.create': 'organization',
  'employees.directory.view': 'organization',
  'settings.currencies.view': 'organization',
};
/** Their own quotations, without costs. */
export const ENGINEER: Record<string, string> = {
  'sales.view': 'own',
  'sales.create': 'own',
  'sales.update': 'own',
  'crm.view': 'own',
  'approvals.requests.create': 'organization',
};

/** Somebody in Cairo with these grants. */
export function seller(permissions: Record<string, string> = MANAGER): MockAnswer {
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions,
      modules: MODULES,
      feature_flags: Object.fromEntries(MODULES.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

/** What a line may name of the catalogue. */
export const FLOW_METER = {
  id: 'p-1',
  number: 'PRD-00001',
  kind: 'equipment' as const,
  name_en: 'Flow meter',
  name_ar: null,
};
const inUnit = (code: string) => ({ id: `u-${code}`, code, name_en: code, name_ar: null });
export const PRODUCTS = [
  {
    ...FLOW_METER,
    brand: 'Synthetic',
    model_number: 'FM-10',
    part_number: null,
    unit: inUnit('PCS'),
  },
  {
    ...FLOW_METER,
    id: 'p-2',
    number: 'PRD-00002',
    name_en: 'Signal cable',
    brand: null,
    model_number: null,
    part_number: null,
    unit: inUnit('M'),
  },
];

export const line = (overrides: Partial<LineRead> = {}): LineRead => ({
  id: 'ln-1',
  section_id: 'sc-1',
  position: 1,
  kind: 'equipment',
  product: null,
  description: 'Level transmitter',
  unit: 'pcs',
  quantity: '4.0000',
  unit_price: '2500.0000',
  amount: '10000.00',
  unit_cost: '1800.0000',
  cost_amount: '7200.00',
  version: 1,
  ...overrides,
});

export const section = (overrides: Partial<SectionRead> = {}): SectionRead => ({
  id: 'sc-1',
  position: 1,
  title: 'Field instruments',
  subtotal: '10000.00',
  lines: [line()],
  version: 1,
  ...overrides,
});

const SUMMARY: RevisionSummary = {
  revision_no: 1,
  status: 'draft',
  title: 'Pumping station panels',
  currency_code: 'EGP',
  subtotal: '10000.00',
  discount_total: '0.00',
  tax_total: '0.00',
  total: '10000.00',
  valid_until: '2027-01-15',
  submitted_at: null,
  approved_at: null,
  sent_on: null,
  answered_on: null,
  created_by: SARA,
  created_at: STAMPS.created_at,
};

export const summary = (overrides: Partial<RevisionSummary> = {}): RevisionSummary => ({
  ...SUMMARY,
  ...overrides,
});

export const revision = (overrides: Partial<RevisionRead> = {}): RevisionRead => ({
  ...SUMMARY,
  contact: null,
  discount_percent: null,
  discount_amount: null,
  tax_percent: null,
  payment_terms: 'Synthetic: 30% advance',
  delivery_terms: null,
  notes: null,
  answer_note: null,
  sections: [section()],
  cost_total: '7200.00',
  margin: '2800.00',
  margin_percent: '28.00',
  uncosted_lines: 0,
  ...overrides,
});

const LISTED: QuotationListItem = {
  id: 'q-1',
  number: 'QUO-00001',
  title: 'Pumping station panels',
  status: 'draft',
  revision_no: 1,
  customer: WATER,
  opportunity: { id: 'o-1', number: 'OPP-00001', title: 'SCADA upgrade' },
  owner: SARA,
  total: { amount: '10000.00', currency: 'EGP' },
  valid_until: '2027-01-15',
  version: 3,
  ...STAMPS,
};

export const listed = (overrides: Partial<QuotationListItem> = {}): QuotationListItem => ({
  ...LISTED,
  ...overrides,
});

/** A quotation whose current revision is `revision`; its status follows the revision's. */
export function quotation(
  overrides: Partial<QuotationRead> = {},
  current: Partial<RevisionRead> = {},
): QuotationRead {
  const status = overrides.status ?? current.status ?? 'draft';
  return {
    ...LISTED,
    approval: null,
    can_update: true,
    can_delete: status === 'draft',
    can_see_costs: true,
    ...overrides,
    status,
    revision: revision({ status, ...current }),
  };
}

export const CURRENCIES = {
  items: ['EGP', 'USD'].map((code) => ({
    code,
    name_en: code,
    name_ar: code,
    symbol: code,
    minor_units: 2,
    is_active: true,
  })),
};

/** Delta Water, as the CRM lists it, and Mona, whom the sales team talks to there. */
export const CUSTOMER = {
  ...WATER,
  segment: null,
  owner: SARA,
  phone: null,
  city: 'Tanta',
  country_code: 'EG',
  status: 'active',
  version: 1,
  ...STAMPS,
};
export const CONTACT = {
  id: 'p-1',
  name: 'Mona (synthetic)',
  job_title: 'Operations manager',
  email: 'mona@customer.example',
  phone: null,
  mobile: null,
  is_primary: true,
  active: true,
  version: 1,
  ...STAMPS,
};

export const SALES_ROUTES: Record<string, MockAnswer> = {
  'get /quotations': page([listed()]),
  'get /quotations/q-1': ok(quotation()),
  'get /quotations/q-1/revisions': ok({ items: [summary()] }),
  'get /quotations/q-1/revisions/1': ok(revision()),
  'get /request-catalog': ok({ items: [] }),
  'get /currencies': ok(CURRENCIES),
  'get /customers': page([CUSTOMER]),
  'get /customers/c-1/contacts': ok({ items: [CONTACT] }),
  'get /opportunities': page([]),
};
