import { RECORD_APPROVAL } from '@tests/utils/approvals';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type {
  BalanceFigures,
  LeaveBalance,
  LeaveBalances,
  LeavePreview,
  LeaveRequestRead,
  LedgerEntry,
} from '../api/leaveApi';
import type { LeavePolicy, LeaveType } from '../api/setUpApi';

// A synthetic team's leave (Rule §25), on Wednesday 16 December 2026 in Cairo. The days are only
// examples, not a claim about anybody's entitlement.
export const NOW = new Date('2026-12-16T09:00:00Z');
const STAMPS = { created_at: '2026-12-01T08:00:00Z', updated_at: '2026-12-01T08:00:00Z' };

export const ME = {
  id: 'e-me',
  employee_code: 'EMP-0001',
  full_name_en: 'Test User (synthetic)',
  full_name_ar: null,
};
export const SARA = {
  id: 'e-sara',
  employee_code: 'EMP-0002',
  full_name_en: 'Sara (synthetic)',
  full_name_ar: null,
};
export const YEAR = { starts_on: '2026-01-01', ends_on: '2026-12-31' };

export const MANAGER_GRANTS = {
  'leave.view': 'organization',
  'leave.calendar.view': 'organization',
  'leave.requests.manage': 'organization',
  'leave.balances.adjust': 'organization',
  'leave.types.manage': 'organization',
  'leave.policies.manage': 'organization',
  'employees.directory.view': 'organization',
  'organizations.view': 'organization',
};

/** Somebody in Cairo with these grants; with none, an employee who only has their own leave. */
export function worker(
  permissions: Record<string, string> = {},
  without: readonly string[] = [],
): MockAnswer {
  const modules = ['leave', 'attendance', 'approvals', 'employees', 'organizations'].filter(
    (id) => !without.includes(id),
  );
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions: { 'approvals.requests.create': 'own', ...permissions },
      modules,
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export const ANNUAL: LeaveType = {
  id: 't-annual',
  code: 'ANNUAL',
  name_en: 'Annual',
  name_ar: 'سنوية',
  is_paid: true,
  has_balance: true,
  also_deducts_from_id: null,
  day_count: 'working_days',
  allows_half_days: true,
  status: 'active',
  version: 2,
  ...STAMPS,
};
export const SICK: LeaveType = {
  ...ANNUAL,
  id: 't-sick',
  code: 'SICK',
  name_en: 'Sickness',
  name_ar: null,
  has_balance: false,
  day_count: 'calendar_days',
  allows_half_days: false,
};
export const CASUAL: LeaveType = {
  ...ANNUAL,
  id: 't-casual',
  code: 'CASUAL',
  name_en: 'Casual',
  name_ar: null,
  also_deducts_from_id: ANNUAL.id,
};

export const FIGURES: BalanceFigures = {
  carried_over: '3.00',
  granted: '21.00',
  adjusted: '0.00',
  used: '-5.50',
  expired: '0.00',
  balance: '18.50',
  pending: '2.00',
  expiring: { on: '2026-12-31', days: '1.50' },
};
const TERMS = {
  earliest_start: '2026-12-16',
  max_days_per_request: null,
  document_after_days: null,
};
export const ANNUAL_BALANCE: LeaveBalance = {
  leave_type: ANNUAL,
  figures: FIGURES,
  terms: TERMS,
};
export const SICK_BALANCE: LeaveBalance = {
  leave_type: SICK,
  figures: null,
  terms: { ...TERMS, earliest_start: '2026-12-09', document_after_days: 2 },
};

export const account = (
  employee = ME,
  balances: LeaveBalance[] = [ANNUAL_BALANCE, SICK_BALANCE],
): LeaveBalances => ({ employee, year: YEAR, balances });

const summary = ({ id, code, name_en, name_ar }: LeaveType) => ({ id, code, name_en, name_ar });

/** Three days of annual leave that the signed-in user asked for. */
export const LEAVE: LeaveRequestRead = {
  id: 'l-1',
  number: 'LV-2026-0001',
  origin: 'request',
  employee: ME,
  leave_type: summary(ANNUAL),
  starts_on: '2026-12-20',
  ends_on: '2026-12-22',
  starts_midday: true,
  ends_midday: false,
  days: '2.50',
  status: 'in_review',
  decided_at: null,
  cancelled_at: null,
  version: 4,
  ...STAMPS,
  counted_days: [],
  confidential: { reason: 'A family visit', cancel_reason: null, files: [] },
  approval: RECORD_APPROVAL,
};

export const PREVIEW: LeavePreview = {
  days: '2.50',
  counted_days: [],
  effects: [
    {
      leave_type: summary(ANNUAL),
      effective_on: '2026-12-20',
      before: '16.50',
      days: '-2.50',
      after: '14.00',
    },
  ],
  refusal: null,
};

export const entry = (overrides: Partial<LedgerEntry> = {}): LedgerEntry => ({
  id: 'x-1',
  employee: ME,
  leave_type: summary(ANNUAL),
  kind: 'accrual',
  effective_on: '2026-01-01',
  days: '21.00',
  leave_request: null,
  reason: null,
  created_at: '2026-01-01T00:00:00Z',
  ...overrides,
});

export const POLICY: LeavePolicy = {
  id: 'p-1',
  leave_type: summary(ANNUAL),
  branch: null,
  starts_on: '2026-06-01',
  ends_on: null,
  accrual: 'yearly',
  steps: [
    { after_months: 0, days: '15.00' },
    { after_months: 6, days: '21.00' },
  ],
  carryover_max_days: '10.00',
  carryover_expires_after_months: 3,
  notice_days: 2,
  backdated_days: 0,
  max_days_per_request: '14.00',
  available_after_months: 6,
  document_after_days: null,
  version: 3,
  ...STAMPS,
};
