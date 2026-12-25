import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { SupplierBankAccountRead, SupplierPriceRead, SupplierRead } from '../api/suppliersApi';

// Synthetic suppliers of a synthetic company (Rule §25).
export const AT = '2026-12-22T08:00:00Z';
const ENTRY = { version: 1, created_at: AT, updated_at: AT };
export const ME = {
  id: '00000000-0000-4000-8000-0000000000aa',
  email: 'test.user@ems-demo.example',
  display_name: 'Test User (synthetic)',
};
export const BUYER = { id: 'user-2', email: 'buyer@example.test', display_name: 'Sami Buyer' };

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const added = (data: unknown): MockAnswer => ({ status: 201, data });

/** Everything that this part of the module lets somebody do. */
export const MANAGER = {
  'procurement.view': 'organization',
  'procurement.requests.create': 'organization',
  'procurement.rfqs.manage': 'organization',
  'procurement.quotations.compare': 'organization',
  'procurement.orders.create': 'organization',
  'procurement.receipts.create': 'organization',
  'procurement.inspections.record': 'organization',
  'procurement.supplier_invoices.view': 'organization',
  'procurement.supplier_invoices.manage': 'organization',
  'procurement.match_exceptions.approve': 'organization',
  'procurement.suppliers.manage': 'organization',
  'procurement.suppliers.approve': 'organization',
  'procurement.prices.view': 'organization',
  'procurement.bank_details.manage': 'organization',
  'inventory.view': 'organization',
  'organizations.view': 'organization',
  'approvals.requests.create': 'organization',
};

export const buyer = (permissions: Record<string, string>): MockAnswer => {
  const modules = ['procurement', 'inventory', 'approvals', 'organizations'];
  const flags = { 'module.procurement': true, 'module.inventory': true };
  return ok(syntheticBootstrap({ permissions, modules, feature_flags: flags }));
};

const named = (id: string, code: string, name: string) => ({
  id,
  code,
  name_en: name,
  name_ar: null,
});
export const CABLES = named('sc-1', 'CAB', 'Cables');
export const PIECE = { ...named('u-1', 'PCS', 'Piece'), decimal_places: 0 };
export const METRE = { ...named('u-2', 'M', 'Metre'), decimal_places: 2 };
export const SENSOR = {
  id: 'p-1',
  number: 'PRD-00001',
  kind: 'equipment' as const,
  tracking: 'none' as const,
  name_en: 'Pressure sensor',
  name_ar: null,
  unit: PIECE,
};
export const DEPARTMENT = named('d-1', 'OPS', 'Operations');
export const STORE = named('w-1', 'WH1', 'Main Store');

export const supplier = (overrides: Partial<SupplierRead> = {}): SupplierRead => ({
  ...ENTRY,
  id: 's-1',
  number: 'SUP-00001',
  name_en: 'Nile Cables',
  name_ar: 'كابلات النيل',
  status: 'active',
  approval_status: 'unreviewed',
  categories: [CABLES],
  phone: '+20225550100',
  email: 'sales@nile-cables.example',
  website: null,
  address: null,
  city: 'Cairo',
  country_code: 'EG',
  tax_registration_no: null,
  commercial_registration_no: null,
  currency_code: 'EGP',
  payment_terms_days: 30,
  payment_terms_note: null,
  lead_time_days: 14,
  notes: null,
  approval_decided_by: null,
  approval_decided_at: null,
  approval_note: null,
  primary_contact: null,
  performance: null,
  can_manage: true,
  can_approve: true,
  can_view_prices: true,
  can_manage_bank_accounts: true,
  ...overrides,
});
export const NILE = { id: 's-1', number: 'SUP-00001', name_en: 'Nile Cables', name_ar: null };
export const DELTA = { id: 's-2', number: 'SUP-00002', name_en: 'Delta Supply', name_ar: null };

export const PRICE: SupplierPriceRead = {
  ...ENTRY,
  id: 'pr-1',
  supplier: NILE,
  product: SENSOR,
  supplier_part_number: 'NC-9',
  unit_price: { amount: '125.5000', currency: 'EGP' },
  min_quantity: '10.0000',
  lead_time_days: null,
  valid_from: '2026-12-01',
  valid_until: null,
};

export const account = (
  overrides: Partial<SupplierBankAccountRead> = {},
): SupplierBankAccountRead => ({
  ...ENTRY,
  id: 'ba-1',
  supplier: NILE,
  bank_name: 'Synthetic Bank',
  holder_name: 'Nile Cables',
  number_type: 'local',
  number_ending: '0001',
  swift_code: null,
  currency_code: 'EGP',
  replaces_id: null,
  status: 'pending',
  requested_by: BUYER,
  decided_by: null,
  decided_at: null,
  decision_note: null,
  ...overrides,
});

const currency = (code: string, name: string) => ({
  code,
  name_en: name,
  name_ar: null,
  is_active: true,
  minor_units: 2,
});

/** What the module's screens usually read. */
export const PROCUREMENT_ROUTES: Record<string, MockAnswer> = {
  'get /suppliers': page([supplier()]),
  'get /suppliers/s-1': ok(supplier()),
  'get /suppliers/s-1/contacts': ok({ items: [] }),
  'get /suppliers/s-1/evaluations': page([]),
  'get /supplier-categories': page([{ ...ENTRY, ...CABLES, status: 'active' }]),
  'get /supplier-prices': page([PRICE]),
  'get /supplier-prices/pr-1': ok(PRICE),
  'get /supplier-bank-accounts': page([account()]),
  'get /supplier-bank-accounts/ba-1': ok(account()),
  'get /products': page([{ ...SENSOR, part_number: null }]),
  'get /units-of-measure': page([PIECE, METRE]),
  'get /departments': page([DEPARTMENT]),
  'get /warehouses': page([STORE]),
  'get /currencies': ok({
    items: [currency('EGP', 'Egyptian Pound'), currency('USD', 'US Dollar')],
  }),
  'get /documents': page([]),
  'get /request-catalog': ok({ items: [] }),
};
