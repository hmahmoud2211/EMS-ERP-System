import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';
import { useFormatters } from '@/localization';

import { type CurrencyTotals, differenceOf } from '../utils/ledgerTotals';

/** What the lines come to on each side, for each of their currencies, and how far apart the sides
 * are. In several currencies only their worth has to balance, which the API works out from the
 * day's rates. */
export function EntryTotals({ totals }: { totals: readonly CurrencyTotals[] }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const [only] = totals;
  if (!only) return null;
  const difference = totals.length === 1 ? differenceOf(only) : null;
  return (
    <AppCard>
      {totals.map(({ currency, debit, credit }) => (
        <DetailRow
          key={currency}
          label={t('finance.entries.totals', { currency })}
          value={[
            t('finance.entries.debit', { amount: format.money(debit, currency) }),
            t('finance.entries.credit', { amount: format.money(credit, currency) }),
            difference &&
              t('finance.entries.difference', { amount: format.money(difference, currency) }),
          ]
            .filter(Boolean)
            .join(' · ')}
        />
      ))}
    </AppCard>
  );
}
