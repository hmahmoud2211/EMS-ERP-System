import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, NoticeCard } from '@/components';

import type { RevisionRead } from '../api/salesApi';
import { useSalesText } from '../hooks/useSalesText';

/** What a revision comes to, and for whoever may see them, what it costs and earns. */
export function RevisionTotals({ revision }: { revision: RevisionRead }) {
  const { t } = useTranslation();
  const text = useSalesText();
  const money = (amount: string) => text.money(amount, revision.currency_code);
  const discount = revision.discount_percent
    ? t('sales.totals.discountPercent', { percent: text.percent(revision.discount_percent) })
    : t('sales.totals.discount');
  const tax = revision.tax_percent
    ? t('sales.totals.taxPercent', { percent: text.percent(revision.tax_percent) })
    : t('sales.totals.tax');
  const costs = revision.cost_total !== undefined;
  return (
    <>
      <AppCard title={t('sales.totals.title')}>
        <DetailRow label={t('sales.totals.subtotal')} value={money(revision.subtotal)} />
        <DetailRow label={discount} value={money(revision.discount_total)} />
        <DetailRow label={tax} value={money(revision.tax_total)} />
        <DetailRow label={t('sales.totals.total')} value={money(revision.total)} />
      </AppCard>
      {costs && (
        <AppCard title={t('sales.costs.title')}>
          <DetailRow
            label={t('sales.costs.total')}
            value={revision.cost_total && money(revision.cost_total)}
          />
          <DetailRow
            label={t('sales.costs.margin')}
            value={revision.margin && money(revision.margin)}
          />
          <DetailRow
            label={t('sales.costs.marginPercent')}
            value={revision.margin_percent && text.percent(revision.margin_percent)}
          />
        </AppCard>
      )}
      {costs && (revision.uncosted_lines ?? 0) > 0 && (
        <NoticeCard
          tone="warning"
          title={t('sales.costs.missingTitle')}
          message={t('sales.costs.missing', { lines: text.count(revision.uncosted_lines ?? 0) })}
        />
      )}
    </>
  );
}
