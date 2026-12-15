import { normalDecimal } from '@/components';
import { orNull } from '@/validation/fields';

import type { EntryRead, LineWrite } from '../api/entriesApi';
import { plainDecimal } from '../schemas/decimalText';
import type { EntryValues, LineValues } from '../schemas/entrySchema';

type LocalizedName = (english?: string | null, arabic?: string | null) => string;

export const emptyLine = (currency: string): LineValues => ({
  account_id: null,
  account_name: '',
  side: 'debit',
  money: { amount: '', currency },
  cost_center_id: null,
  cost_center_name: '',
  analytic_account_id: null,
  finance_partner_id: null,
  description: '',
});

export const toEntryValues = (entry: EntryRead, name: LocalizedName): EntryValues => ({
  journal_id: entry.journal.id,
  entry_date: entry.entry_date,
  description: entry.description,
  lines: entry.lines.map((line) => ({
    account_id: line.account.id,
    account_name: name(line.account.name_en, line.account.name_ar),
    side: line.debit === null ? 'credit' : 'debit',
    money: {
      amount: plainDecimal(line.debit ?? line.credit ?? ''),
      currency: line.currency_code,
    },
    cost_center_id: line.cost_center?.id ?? null,
    cost_center_name: line.cost_center
      ? name(line.cost_center.name_en, line.cost_center.name_ar)
      : '',
    analytic_account_id: line.analytic_account?.id ?? null,
    finance_partner_id: line.finance_partner?.id ?? null,
    description: line.description ?? '',
  })),
});

function toLine(line: LineValues): LineWrite {
  const amount = normalDecimal(line.money.amount);
  return {
    account_id: line.account_id ?? '',
    debit: line.side === 'debit' ? amount : null,
    credit: line.side === 'credit' ? amount : null,
    currency_code: line.money.currency,
    cost_center_id: line.cost_center_id,
    analytic_account_id: line.analytic_account_id,
    finance_partner_id: line.finance_partner_id,
    description: orNull(line.description),
  };
}

export const toEntryBody = (values: EntryValues) => ({
  journal_id: values.journal_id ?? '',
  entry_date: values.entry_date ?? '',
  description: values.description,
  lines: values.lines.map(toLine),
});
