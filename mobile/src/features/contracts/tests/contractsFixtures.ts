import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  ContractListItem,
  ContractRead,
  GuaranteeRead,
  MilestoneRead,
  VariationDetail,
  VariationRead,
} from '../api/contractsApi';

// A synthetic contract with a synthetic water company (Rule §25), read in Cairo on 20 December
// 2026.
export const NOW = new Date('2026-12-20T09:00:00Z');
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

const MODULES = [
  'contracts',
  'sales',
  'tenders',
  'crm',
  'approvals',
  'employees',
  'documents',
  'projects',
];

/** Over the organization's contracts, with their figures: the sales manager (PERMISSIONS §6.3). */
export const MANAGER: Record<string, string> = {
  'contracts.view': 'organization',
  'contracts.create': 'organization',
  'contracts.update': 'organization',
  'contracts.delete': 'organization',
  'contracts.financials.view': 'organization',
  'contracts.variations.manage': 'organization',
  'contracts.amendments.manage': 'organization',
  'sales.view': 'organization',
  'tenders.view': 'organization',
  'crm.view': 'organization',
  'documents.view': 'organization',
  'employees.directory.view': 'organization',
  'settings.currencies.view': 'organization',
};
/** Their own contracts, read only: a sales engineer. */
export const ENGINEER: Record<string, string> = { 'contracts.view': 'own' };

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

const LISTED: ContractListItem = {
  id: 'k-1',
  number: 'CON-2026-00001',
  title: 'Pump station SCADA',
  status: 'draft',
  customer: WATER,
  opportunity: null,
  owner: SARA,
  value: { amount: '1000000.0000', currency: 'EGP' },
  starts_on: '2027-01-01',
  ends_on: '2027-12-31',
  version: 3,
  ...STAMPS,
};

export const listed = (overrides: Partial<ContractListItem> = {}): ContractListItem => ({
  ...LISTED,
  ...overrides,
});

export const milestone = (overrides: Partial<MilestoneRead> = {}): MilestoneRead => ({
  id: 'm-1',
  position: 1,
  title: 'Delivery of the panels',
  amount: '600000.0000',
  percent: '60.00',
  due_on: '2027-03-01',
  variation_id: null,
  version: 1,
  ...overrides,
});

export const guarantee = (overrides: Partial<GuaranteeRead> = {}): GuaranteeRead => ({
  id: 'g-1',
  kind: 'performance',
  issuer: 'Synthetic Bank',
  reference: 'PB-0001',
  amount: { amount: '100000.0000', currency: 'EGP' },
  issued_on: '2026-12-10',
  expires_on: '2027-12-31',
  remind_days_before: 30,
  status: 'active',
  released_on: null,
  expired: false,
  note: null,
  version: 1,
  ...overrides,
});

/** Its milestones come to its value, so it may go for approval. */
export const contract = (overrides: Partial<ContractRead> = {}): ContractRead => ({
  ...LISTED,
  source: { quotation_id: 'q-1', revision_no: 2, tender_id: null },
  currency_code: 'EGP',
  tax_percent: '14.00',
  payment_terms: 'Synthetic: 30 days from each invoice',
  advance_percent: '10.00',
  advance: { amount: '100000.00', currency: 'EGP' },
  retention_percent: '5.00',
  retention: { amount: '50000.00', currency: 'EGP' },
  warranty_months: 12,
  warranty_remind_days_before: 30,
  warranty_ends_on: null,
  approved_at: null,
  signed_on: null,
  completed_on: null,
  terminated_on: null,
  termination_reason: null,
  milestones: [
    milestone(),
    milestone({ id: 'm-2', position: 2, title: 'Handover', amount: '400000.0000', due_on: null }),
  ],
  milestones_total: { amount: '1000000.0000', currency: 'EGP' },
  guarantees: [guarantee()],
  amendments: [],
  approval: null,
  expected_cost: '700000.0000',
  margin: '300000.0000',
  margin_percent: '30.00',
  can_update: true,
  can_delete: true,
  can_manage_variations: false,
  can_answer_variations: false,
  can_see_financials: true,
  ...overrides,
});

/** Approved on 15 December and signed on the 16th: variations are raised on it. */
export const ACTIVE = {
  status: 'active' as const,
  approved_at: '2026-12-15T10:00:00Z',
  signed_on: '2026-12-16',
  can_delete: false,
  can_manage_variations: true,
  can_answer_variations: true,
};

export const variation = (overrides: Partial<VariationRead> = {}): VariationRead => ({
  id: 'v-1',
  contract_id: 'k-1',
  number: 'CON-2026-00001 V1',
  variation_no: 1,
  title: 'Two more pumps',
  description: null,
  amount: '120000.0000',
  extension_days: 30,
  cost_estimate: '80000.0000',
  bill_on: null,
  status: 'draft',
  submitted_at: null,
  approved_at: null,
  answered_on: null,
  answer_note: null,
  version: 1,
  created_at: STAMPS.created_at,
  ...overrides,
});

export const variationDetail = (overrides: Partial<VariationDetail> = {}): VariationDetail => ({
  ...variation(),
  contract_title: LISTED.title,
  currency_code: 'EGP',
  approval: null,
  can_manage: true,
  can_answer: true,
  ...overrides,
});

export const CONTRACT_ROUTES: Record<string, MockAnswer> = {
  'get /contracts': page([listed()]),
  'get /contracts/k-1': ok(contract()),
  'get /contracts/k-1/variations': ok([]),
  'get /contract-variations/v-1': ok(variationDetail()),
  'get /document-links': page([]),
  'get /request-catalog': ok({ items: [] }),
  'get /currencies': ok({
    items: ['EGP', 'USD'].map((code) => ({
      code,
      name_en: code,
      name_ar: code,
      symbol: code,
      minor_units: 2,
      is_active: true,
    })),
  }),
  'get /quotations': page([]),
  'get /tenders': page([]),
};
