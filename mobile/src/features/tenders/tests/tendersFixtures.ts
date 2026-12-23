import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { syntheticFile } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { Schema } from '@/api';

import type { DeadlineRead, TenderListItem, TenderRead, UpcomingDeadline } from '../api/tendersApi';

// A synthetic tender of a synthetic water company (Rule §25), read in Cairo on 20 December 2026.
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

const MODULES = ['tenders', 'sales', 'crm', 'employees', 'settings', 'documents', 'contracts'];

/** Over the organization's tenders: the sales manager (PERMISSIONS §4.3). */
export const MANAGER: Record<string, string> = {
  'tenders.view': 'organization',
  'tenders.create': 'organization',
  'tenders.update': 'organization',
  'tenders.delete': 'organization',
  'tenders.submit': 'organization',
  'tenders.documents.manage': 'organization',
  'sales.view': 'organization',
  'crm.view': 'organization',
  'documents.view': 'organization',
  'employees.directory.view': 'organization',
  'settings.currencies.view': 'organization',
};
/** Their team's tenders, which they prepare but don't hand in: a sales engineer. */
export const ENGINEER: Record<string, string> = {
  'tenders.view': 'team',
  'tenders.create': 'team',
  'tenders.update': 'team',
  'tenders.documents.manage': 'team',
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

/** Due on 5 January 2027 at noon in Cairo, a day's reminder before. */
export const deadline = (overrides: Partial<DeadlineRead> = {}): DeadlineRead => ({
  id: 'dl-1',
  kind: 'submission',
  title: null,
  due_at: '2027-01-05T10:00:00Z',
  remind_minutes_before: 1440,
  version: 1,
  ...overrides,
});

const LISTED: TenderListItem = {
  id: 't-1',
  number: 'TND-2026-00001',
  kind: 'public_tender',
  title: 'Wastewater plant SCADA',
  status: 'open',
  customer: WATER,
  opportunity: null,
  owner: SARA,
  reference: 'SYN-RFP-17',
  estimated_value: { amount: '2500000.00', currency: 'EGP' },
  submission_due_at: '2027-01-05T10:00:00Z',
  version: 2,
  ...STAMPS,
};

export const listed = (overrides: Partial<TenderListItem> = {}): TenderListItem => ({
  ...LISTED,
  ...overrides,
});

export const OFFER = {
  id: 'q-1',
  number: 'QUO-00001',
  title: 'SCADA offer',
  status: 'approved' as const,
  revision_no: 2,
  total: { amount: '2400000.00', currency: 'EGP' },
};

export const tender = (overrides: Partial<TenderRead> = {}): TenderRead => ({
  ...LISTED,
  description: null,
  currency_code: 'EGP',
  needs_technical_offer: true,
  needs_commercial_offer: true,
  quotation_id: null,
  commercial_offer: null,
  technical_link_id: null,
  submitted_at: null,
  submitted_revision_no: null,
  outcome_on: null,
  outcome_note: null,
  awarded_value: null,
  deadlines: [deadline()],
  created_by: SARA,
  can_update: true,
  can_delete: true,
  can_submit: true,
  can_manage_documents: true,
  ...overrides,
});

export const upcoming = (overrides: Partial<UpcomingDeadline> = {}): UpcomingDeadline => ({
  ...deadline({ id: 'dl-2', kind: 'site_visit', due_at: '2026-12-22T08:00:00Z' }),
  tender: {
    id: 't-1',
    number: LISTED.number,
    kind: LISTED.kind,
    title: LISTED.title,
    status: 'open',
  },
  ...overrides,
});

/** The technical offer, one of the tender's own documents. */
export const PROPOSAL: Schema<'DocumentLinkRead'> = {
  id: 'k-1',
  record_type: 'tenders.tender',
  record_id: 't-1',
  document: {
    id: 'doc-1',
    number: 'DOC-2026-0001',
    title: 'Technical proposal (synthetic)',
    folder_id: null,
    category: null,
    confidentiality: 'internal',
    status: 'approved',
    tags: [],
    expires_on: null,
    owner: SARA,
    current_version_no: 1,
    file: syntheticFile('proposal'),
    version: 1,
    ...STAMPS,
  },
  created_by: SARA,
  created_at: STAMPS.created_at,
};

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

const CURRENCIES = {
  items: ['EGP', 'USD'].map((code) => ({
    code,
    name_en: code,
    name_ar: code,
    symbol: code,
    minor_units: 2,
    is_active: true,
  })),
};

export const TENDER_ROUTES: Record<string, MockAnswer> = {
  'get /tenders': page([listed()]),
  'get /tenders/t-1': ok(tender()),
  'get /tender-deadlines': page([upcoming()]),
  'get /document-links': page([]),
  'get /currencies': ok(CURRENCIES),
  'get /customers': page([CUSTOMER]),
  'get /opportunities': page([]),
  'get /quotations': page([]),
};
