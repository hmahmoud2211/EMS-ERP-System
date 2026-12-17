import { createI18n } from '@/localization/i18n';

import { createPolicySchema, MAX_STEPS } from '../schemas/setUpSchemas';
import {
  EMPTY_POLICY,
  EMPTY_TYPE,
  toPolicyBody,
  toPolicyValues,
  toTypeBody,
} from '../utils/setUpValues';
import { ANNUAL, POLICY } from './leaveFixtures';

const schema = createPolicySchema(createI18n('en').t);
const problems = (values: typeof EMPTY_POLICY) =>
  schema.safeParse(values).error?.issues.map(({ path }) => path.join('.')) ?? [];
const VALUES = toPolicyValues(POLICY);

describe('a policy', () => {
  it('comes into the form and goes back as it was', () => {
    expect(VALUES).toMatchObject({
      has_balance: true,
      steps: [
        { after_months: '0', days: '15' },
        { after_months: '6', days: '21' },
      ],
      carryover_max_days: '10',
      notice_days: '2',
      // No limit is an empty field, not a zero.
      backdated_days: '',
      document_after_days: '',
    });
    expect(problems(VALUES)).toEqual([]);
    expect(toPolicyBody(VALUES)).toEqual({
      leave_type_id: ANNUAL.id,
      branch_id: null,
      starts_on: '2026-06-01',
      ends_on: null,
      accrual: 'yearly',
      steps: [
        { after_months: 0, days: '15' },
        { after_months: 6, days: '21' },
      ],
      carryover_max_days: '10',
      carryover_expires_after_months: 3,
      notice_days: 2,
      backdated_days: 0,
      max_days_per_request: '14',
      available_after_months: 6,
      document_after_days: null,
    });
  });

  it('tells a limit of zero from none', () => {
    const none = { ...POLICY, carryover_max_days: '0.00', document_after_days: 0 };
    const values = toPolicyValues(none);
    expect(values).toMatchObject({ carryover_max_days: '0', document_after_days: '0' });
    expect(toPolicyBody(values)).toMatchObject({
      carryover_max_days: '0',
      document_after_days: 0,
    });
  });

  it('of a type without a balance gives nothing, whatever was typed for another', () => {
    const values = { ...VALUES, has_balance: false };
    expect(toPolicyBody(values)).toMatchObject({
      accrual: null,
      steps: [],
      carryover_max_days: null,
      carryover_expires_after_months: null,
      notice_days: 2,
    });
    // What isn't shown isn't asked for either.
    const unseen = { accrual: null, steps: EMPTY_POLICY.steps, carryover_max_days: 'x' };
    expect(problems({ ...values, ...unseen })).toEqual([]);
    expect(problems({ ...VALUES, ...unseen })).toHaveLength(3);
    const without = { ...POLICY, accrual: null, steps: [], carryover_max_days: null };
    expect(toPolicyValues(without)).toMatchObject({ has_balance: false });
  });

  it('suggests no number of days, and asks for what it needs', () => {
    expect(EMPTY_POLICY.steps).toEqual([{ after_months: '0', days: '' }]);
    const started = { ...EMPTY_POLICY, has_balance: true };
    expect(problems(started)).toEqual(['leave_type_id', 'starts_on', 'accrual', 'steps.0.days']);
    // Nothing given at all is a policy too.
    const typed = {
      ...started,
      leave_type_id: ANNUAL.id,
      starts_on: '2027-01-01',
      accrual: 'monthly' as const,
      steps: [{ after_months: '0', days: '0' }],
    };
    expect(problems(typed)).toEqual([]);
  });

  it('has steps that follow each other', () => {
    const steps = ['0', '12', '12', '6'].map((after_months) => ({ after_months, days: '21' }));
    expect(problems({ ...VALUES, steps })).toEqual([
      'steps.2.after_months',
      'steps.3.after_months',
    ]);
    // What a type without a balance was given before counts for nothing.
    expect(problems({ ...VALUES, steps, has_balance: false })).toEqual([]);
    const many = Array.from({ length: MAX_STEPS + 1 }, (_, index) => ({
      after_months: String(index),
      days: '21',
    }));
    expect(problems({ ...VALUES, steps: many })).toEqual(['steps']);
  });

  it('is asked for ahead or afterwards, and ends after it begins', () => {
    expect(problems({ ...VALUES, backdated_days: '7' })).toEqual(['backdated_days']);
    expect(problems({ ...VALUES, notice_days: '0', backdated_days: '7' })).toEqual([]);
    expect(problems({ ...VALUES, ends_on: '2026-05-31' })).toEqual(['ends_on']);
    const limits = {
      carryover_expires_after_months: '12',
      backdated_days: '366',
      max_days_per_request: '0',
      available_after_months: '601',
      document_after_days: '367',
      notice_days: '',
    };
    expect(problems({ ...VALUES, ...limits })).toEqual([
      'backdated_days',
      'max_days_per_request',
      'available_after_months',
      'document_after_days',
      'carryover_expires_after_months',
    ]);
  });
});

it('a type is sent with the names it has', () => {
  expect(toTypeBody({ ...EMPTY_TYPE, code: 'ANNUAL', name_en: 'Annual' })).toEqual({
    code: 'ANNUAL',
    name_en: 'Annual',
    name_ar: null,
    is_paid: true,
    has_balance: true,
    also_deducts_from_id: null,
    day_count: 'working_days',
    allows_half_days: false,
  });
});
