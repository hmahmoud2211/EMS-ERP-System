import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { joinDetails, type TranslationKey, useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { plainDecimal } from '@/utils/decimals';
import type { EntryRead, LineRead } from '../api/entriesApi';
import { useEntryActions } from './useEntryActions';
import { entries, useFinanceSettingsQuery } from './useFinanceQueries';

const KINDS: Record<string, TranslationKey> = {
  manual: 'finance.entries.kinds.manual',
  reversal: 'finance.entries.kinds.reversal',
};

/** One entry with its lines, as it was written and, once posted, as the ledger has it. */
export function useJournalEntryScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { entryId = '' } = useLocalSearchParams<{ entryId: string }>();
  const allowed = can('finance.journal_entries.view');
  const query = entries.useOne(entryId, allowed);
  const entry = query.data;
  const me = useBootstrapQuery().data?.user.id;
  const settings = useFinanceSettingsQuery(can('finance.view')).data;
  // While the organization has set no amount, whoever prepared an entry never posts it.
  const mustBeOther =
    entry?.status === 'draft' &&
    entry.prepared_by?.id === me &&
    settings?.dual_control_threshold === null;
  const actions = useEntryActions(entry, mustBeOther);

  const line = (each: LineRead) => {
    const { currency_code: currency, exchange_rate: rate } = each;
    const side: 'debit' | 'credit' = each.debit === null ? 'credit' : 'debit';
    const amount = each.debit ?? each.credit ?? '0';
    // A posted line has both: zero on the side it isn't on.
    const base = side === 'debit' ? each.base_debit : each.base_credit;
    const foreign = entry && currency !== entry.base_currency_code && rate && base;
    const title = name(each.account.name_en, each.account.name_ar);
    const shown = format.money(amount, currency);
    const converted =
      foreign &&
      t('finance.entries.converted', {
        rate: format.decimal(plainDecimal(rate)),
        amount: format.money(base, entry.base_currency_code),
      });
    const subtitle = joinDetails([
      each.account.code,
      each.cost_center && name(each.cost_center.name_en, each.cost_center.name_ar),
      each.analytic_account && name(each.analytic_account.name_en, each.analytic_account.name_ar),
      each.finance_partner && name(each.finance_partner.name_en, each.finance_partner.name_ar),
      each.description,
    ]);
    return {
      key: String(each.line_no),
      side,
      amount: shown,
      title,
      subtitle,
      meta: converted || undefined,
      accessibilityLabel: [
        title,
        subtitle,
        t(`finance.entries.${side}`, { amount: shown }),
        converted,
      ]
        .filter(Boolean)
        .join(t('app.listSeparator')),
    };
  };
  const view = (each: EntryRead) => {
    const kind = KINDS[each.posting_kind];
    return {
      status: each.status,
      rows: [
        { label: t('finance.entries.number'), value: each.number },
        { label: t('finance.entries.date'), value: format.calendarDate(each.entry_date, 'long') },
        {
          label: t('finance.journals.one'),
          value: name(each.journal.name_en, each.journal.name_ar),
        },
        { label: t('finance.entries.description'), value: each.description },
        { label: t('finance.entries.kind'), value: kind ? t(kind) : each.posting_kind },
        { label: t('finance.entries.preparedBy'), value: each.prepared_by?.display_name },
        ...(each.posted_at
          ? [
              { label: t('finance.entries.postedBy'), value: each.posted_by?.display_name },
              { label: t('finance.entries.postedAt'), value: format.dateTime(each.posted_at) },
            ]
          : []),
      ],
      lines: each.lines.map(line),
      totals: each.totals.map(({ currency_code, debit, credit }) => ({
        currency: currency_code,
        debit,
        credit,
      })),
    };
  };
  return {
    allowed,
    query,
    title: entry?.number ?? t(entry ? 'finance.entries.draft' : 'finance.entries.one'),
    entry: entry && view(entry),
    mustBeOther,
    actions,
  };
}
