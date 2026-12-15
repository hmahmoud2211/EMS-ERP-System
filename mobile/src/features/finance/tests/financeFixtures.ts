import { syntheticUser } from '@tests/utils/bootstrap';

import type { EntryRead, LineRead } from '../api/entriesApi';
import type { AccountRead, FiscalYearRead, JournalRead } from '../api/structuresApi';

const person = (id: string, name: string) => ({
  id,
  email: `${name.toLowerCase()}@ems-demo.example`,
  display_name: `${name} (synthetic)`,
});
const OMAR = person('u2', 'Omar');
const ME = person(syntheticUser().id, 'Test');

const STAMPS = { created_at: '2026-01-01T12:00:00Z', updated_at: '2026-01-01T12:00:00Z' };

/** Synthetic books (Rule §25); not a proposal for anyone's chart of accounts. */
export function syntheticAccount(id: string, overrides: Partial<AccountRead> = {}): AccountRead {
  return {
    id,
    code: '1110',
    name_en: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
    name_ar: null,
    account_type: 'asset',
    subtype: 'bank',
    parent: null,
    is_postable: true,
    currency_code: null,
    status: 'active',
    version: 2,
    ...STAMPS,
    ...overrides,
  };
}

export const ASSETS = syntheticAccount('assets', {
  code: '1000',
  subtype: null,
  is_postable: false,
});
export const BANK = syntheticAccount('bank', { parent: ASSETS, currency_code: 'EGP' });
export const RENT = syntheticAccount('rent', {
  code: '5100',
  account_type: 'expense',
  subtype: 'operating_expense',
});

export const GENERAL: JournalRead = {
  id: 'general',
  code: 'GEN',
  name_en: 'General (synthetic)',
  name_ar: null,
  journal_type: 'general',
  is_default: true,
  status: 'active',
  version: 3,
  ...STAMPS,
};

export const YEAR: FiscalYearRead = {
  id: 'fy',
  name: 'FY2027',
  start_date: '2027-01-01',
  end_date: '2027-12-31',
  created_at: STAMPS.created_at,
  periods: [
    {
      id: 'jan',
      period_no: 1,
      start_date: '2027-01-01',
      end_date: '2027-01-31',
      status: 'locked',
      locked_at: '2027-02-03T09:00:00Z',
      locked_by: OMAR,
      version: 2,
    },
    {
      id: 'feb',
      period_no: 2,
      start_date: '2027-02-01',
      end_date: '2027-02-28',
      status: 'open',
      locked_at: null,
      locked_by: null,
      version: 1,
    },
  ],
};

function line(line_no: number, overrides: Partial<LineRead>): LineRead {
  return {
    line_no,
    account: RENT,
    debit: null,
    credit: null,
    currency_code: 'EGP',
    exchange_rate: null,
    base_debit: null,
    base_credit: null,
    cost_center: null,
    analytic_account: null,
    finance_partner: null,
    description: null,
    ...overrides,
  };
}

/** A draft that the signed-in user prepared. */
export const DRAFT: EntryRead = {
  id: 'e1',
  number: null,
  journal: GENERAL,
  entry_date: '2027-02-10',
  description: 'February rent',
  status: 'draft',
  posting_kind: 'manual',
  total: null,
  base_currency_code: 'EGP',
  prepared_by: ME,
  version: 5,
  ...STAMPS,
  lines: [
    line(1, { debit: '1500.0000', description: 'Office' }),
    line(2, { account: BANK, credit: '1500.0000' }),
  ],
  totals: [{ currency_code: 'EGP', debit: '1500.0000', credit: '1500.0000' }],
  source_type: null,
  source_id: null,
  posted_by: null,
  posted_at: null,
  reversal_of: null,
  reversed_by: null,
  can_update: true,
};

export const POSTED: EntryRead = {
  ...DRAFT,
  id: 'e2',
  number: 'GEN-2027-00001',
  status: 'posted',
  total: '5063.0000',
  posted_by: OMAR,
  posted_at: '2027-02-11T09:00:00Z',
  can_update: false,
  lines: [
    line(1, {
      debit: '100.0000',
      currency_code: 'USD',
      exchange_rate: '50.63000000',
      base_debit: '5063.0000',
      base_credit: '0.0000',
    }),
    line(2, {
      account: BANK,
      credit: '5063.0000',
      exchange_rate: '1',
      base_debit: '0.0000',
      base_credit: '5063.0000',
    }),
  ],
  totals: [
    { currency_code: 'USD', debit: '100.0000', credit: '0.0000' },
    { currency_code: 'EGP', debit: '0.0000', credit: '5063.0000' },
  ],
};
