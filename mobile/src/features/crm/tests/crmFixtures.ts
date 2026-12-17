import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  ActivityRead,
  ContactRead,
  CustomerRead,
  LeadRead,
  OpportunityRead,
  RatingRead,
} from '../api/crmApi';
import type { EntryRead, StageRead, StageSummary } from '../api/setUpApi';

// Synthetic customers of a synthetic company (Rule §25), read in Cairo on 17 December 2026.
export const NOW = new Date('2026-12-17T09:00:00Z');
const STAMPS = { created_at: '2026-12-10T08:00:00Z', updated_at: '2026-12-10T08:00:00Z' };

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const added = (data: unknown): MockAnswer => ({ status: 201, data });

export const ME = {
  id: syntheticUser().id,
  email: 'test.user@ems-demo.example',
  display_name: 'Test User (synthetic)',
};
export const SARA = { id: 'u-sara', email: 'sara@example.test', display_name: 'Sara (synthetic)' };

const MODULES = ['crm', 'employees', 'calendar', 'settings'];

/** Grants that all reach as far: over one's own records, or over the organization's. */
export const over = (scope: string, ...codes: string[]) =>
  Object.fromEntries(codes.map((code) => [`crm.${code}`, scope]));

export const MANAGER = {
  ...over(
    'organization',
    ...['view', 'create', 'update', 'delete', 'activities.manage', 'pipeline.manage'],
  ),
  'employees.directory.view': 'organization',
  'settings.currencies.view': 'organization',
  'calendar.view': 'organization',
};
/** Sees and changes only their own. */
export const ENGINEER = over('own', 'view', 'create', 'update', 'activities.manage');

/** Somebody in Cairo with these grants. */
export function seller(
  permissions: Record<string, string> = MANAGER,
  modules: readonly string[] = MODULES,
): MockAnswer {
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions,
      modules: [...modules],
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export const UTILITIES = { id: 'g-utilities', name_en: 'Utilities', name_ar: 'المرافق' };
export const EXHIBITION = { id: 's-exhibition', name_en: 'Exhibition', name_ar: null };
export const PRICE = { id: 'r-price', name_en: 'Price', name_ar: null };
export const entry = (of: { id: string; name_en: string; name_ar: string | null }): EntryRead => ({
  ...of,
  active: true,
  version: 1,
  ...STAMPS,
});

const WATER = {
  id: 'c-1',
  number: 'CUS-00001',
  kind: 'company' as const,
  name_en: 'Delta Water',
  name_ar: 'مياه الدلتا',
};
const MONA = {
  id: 'p-1',
  name: 'Mona (synthetic)',
  job_title: 'Operations manager',
  email: 'mona@customer.example',
  phone: null,
  mobile: '+20 100 000 0001',
};

export const contact = (overrides: Partial<ContactRead> = {}): ContactRead => ({
  ...MONA,
  is_primary: true,
  active: true,
  version: 2,
  ...STAMPS,
  ...overrides,
});

export const customer = (overrides: Partial<CustomerRead> = {}): CustomerRead => ({
  ...WATER,
  segment: UTILITIES,
  owner: SARA,
  phone: '+20 2 0000 0000',
  city: 'Tanta',
  country_code: 'EG',
  status: 'active',
  version: 3,
  ...STAMPS,
  tax_registration_no: 'SYN-100-200',
  commercial_registration_no: null,
  email: 'office@customer.example',
  website: 'customer.example',
  address: null,
  currency_code: 'EGP',
  notes: null,
  primary_contact: contact(),
  satisfaction: { average: '4.5', count: 2 },
  can_update: true,
  can_delete: false,
  ...overrides,
});

export const rating = (overrides: Partial<RatingRead> = {}): RatingRead => ({
  id: 'a-1',
  score: 4,
  rated_on: '2026-11-20',
  contact: MONA,
  comment: 'Quick to answer.',
  created_by: SARA,
  created_at: '2026-11-20T10:00:00Z',
  ...overrides,
});

export const lead = (overrides: Partial<LeadRead> = {}): LeadRead => ({
  id: 'l-1',
  number: 'LEAD-00001',
  subject: 'Level meters for a pump station',
  status: 'new',
  company_name: 'Nile Irrigation',
  contact_name: 'Tarek (synthetic)',
  source: EXHIBITION,
  owner: SARA,
  value: { amount: '250000.0000', currency: 'EGP' },
  version: 1,
  ...STAMPS,
  job_title: 'Engineer',
  email: null,
  phone: '+20 100 000 0002',
  city: null,
  notes: 'Asked for a visit.',
  disqualified_reason: null,
  customer: null,
  opportunity: null,
  can_update: true,
  can_qualify: true,
  can_delete: true,
  ...overrides,
});

const at = (
  position: number,
  name: string,
  outcome: StageRead['outcome'],
  probability: string,
  active = true,
): StageRead => ({
  id: `g-${name.toLowerCase().replace(' ', '-')}`,
  name_en: name,
  name_ar: null,
  active,
  version: 1,
  ...STAMPS,
  outcome,
  position,
  probability,
});
export const STAGES = [
  at(1, 'New lead', 'open', '10.00'),
  at(2, 'Old stage', 'open', '20.00', false),
  at(3, 'Quotation', 'open', '60.00'),
  at(4, 'Won', 'won', '100.00'),
  at(5, 'Lost', 'lost', '0.00'),
];
export function stage(name: string): StageSummary {
  const found = STAGES.find(({ name_en: named }) => named === name);
  if (!found) throw new Error(`No stage ${name}`);
  const { id, name_en, name_ar, outcome } = found;
  return { id, name_en, name_ar, outcome };
}

export const opportunity = (overrides: Partial<OpportunityRead> = {}): OpportunityRead => ({
  id: 'o-1',
  number: 'OPP-00001',
  title: 'SCADA for Tanta',
  customer: WATER,
  stage: stage('Quotation'),
  probability: '60.00',
  value: { amount: '1200000.0000', currency: 'EGP' },
  expected_close_on: '2026-12-30',
  owner: SARA,
  closed_at: null,
  version: 4,
  ...STAMPS,
  contact: MONA,
  source: EXHIBITION,
  lead: null,
  lost_reason: null,
  description: 'Two stations.',
  can_update: true,
  can_delete: true,
  ...overrides,
});

export const activity = (overrides: Partial<ActivityRead> = {}): ActivityRead => ({
  id: 'v-1',
  kind: 'call',
  subject: 'Call about the offer',
  status: 'planned',
  scheduled_at: '2026-12-20T08:00:00Z',
  done_at: null,
  owner: SARA,
  customer: WATER,
  contact: MONA,
  lead: null,
  opportunity: { id: 'o-1', number: 'OPP-00001', title: 'SCADA for Tanta' },
  notes: 'Ask about the panels.',
  result: null,
  remind_minutes_before: 60,
  can_change: true,
  version: 1,
  created_by: SARA,
  ...STAMPS,
  ...overrides,
});

const worth = (amount: string) => [{ amount, currency: 'EGP' }];
export const SUMMARY = {
  stages: [
    { stage: stage('New lead'), count: 0, values: [], weighted: [] },
    {
      stage: stage('Quotation'),
      count: 1,
      values: worth('1200000.0000'),
      weighted: worth('720000.0000'),
    },
    { stage: stage('Won'), count: 0, values: [], weighted: [] },
    { stage: stage('Lost'), count: 0, values: [], weighted: [] },
  ],
  open: { count: 1, values: worth('1200000.0000'), weighted: worth('720000.0000') },
};

/** What the module's screens read beside their own records. */
export const CRM_ROUTES: Record<string, MockAnswer> = {
  'get /customers': page([customer()]),
  'get /customers/c-1': ok(customer()),
  'get /customers/c-1/contacts': ok({ items: [contact()] }),
  'get /customers/c-1/ratings': page([rating()]),
  'get /leads': page([lead()]),
  'get /leads/l-1': ok(lead()),
  'get /opportunities': page([opportunity()]),
  'get /opportunities/summary': ok(SUMMARY),
  'get /opportunities/o-1': ok(opportunity()),
  'get /opportunities/o-1/stage-changes': ok({ items: [] }),
  'get /crm-activities': page([activity()]),
  'get /crm-activities/v-1': ok(activity()),
  'get /pipeline-stages': ok({ items: STAGES }),
  'get /customer-segments': page([entry(UTILITIES)]),
  'get /lead-sources': page([entry(EXHIBITION)]),
  'get /lost-reasons': page([entry(PRICE)]),
};
