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
  return totals.map((each) => {
    const { currency, debit, credit } = each;
    const difference = totals.length === 1 ? differenceOf(each) : null;
    return (
      <AppCard key={currency} title={t('finance.entries.totals', { currency })}>
        <DetailRow label={t('finance.entries.sides.debit')} value={format.money(debit, currency)} />
        <DetailRow
          label={t('finance.entries.sides.credit')}
          value={format.money(credit, currency)}
        />
        {difference && (
          <DetailRow
            label={t('finance.entries.difference')}
            value={format.money(difference, currency)}
          />
        )}
      </AppCard>
    );
  });
}
