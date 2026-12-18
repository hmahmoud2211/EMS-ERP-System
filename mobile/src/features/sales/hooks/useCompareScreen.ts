import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { usePermissions } from '@/permissions';

import { type CompareText, compareRevisions } from '../utils/compareRevisions';
import { useRevisionQuery } from './useSalesQueries';
import { useSalesText } from './useSalesText';

/** Two revisions of a quotation side by side: `from` the earlier, `to` the later. */
export function useCompareScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { moduleOn } = usePermissions();
  const params = useLocalSearchParams<{ quotationId: string; from?: string; to?: string }>();
  const quotationId = params.quotationId ?? '';
  const [from, to] = [Number(params.from) || 0, Number(params.to) || 0];
  const allowed = moduleOn('sales');
  const earlier = useRevisionQuery(quotationId, from, allowed);
  const later = useRevisionQuery(quotationId, to, allowed);
  const groups = useMemo(() => {
    if (!earlier.data || !later.data) return null;
    const compared: CompareText = {
      money: text.money,
      day: text.day,
      line: (line, currency) =>
        t('sales.compare.line', {
          measure: text.measure(line, currency),
          amount: text.money(line.amount, currency),
        }),
      labels: {
        totals: t('sales.totals.title'),
        terms: t('sales.terms.title'),
        currency: t('sales.fields.currency'),
        subtotal: t('sales.totals.subtotal'),
        discount: t('sales.totals.discount'),
        tax: t('sales.totals.tax'),
        total: t('sales.totals.total'),
        validUntil: t('sales.fields.validUntil'),
        cost: t('sales.costs.total'),
        margin: t('sales.costs.margin'),
        sectionTotal: t('sales.sections.subtotal'),
        payment: t('sales.fields.paymentTerms'),
        delivery: t('sales.fields.deliveryTerms'),
        notes: t('sales.fields.notes'),
      },
    };
    return compareRevisions(earlier.data, later.data, compared);
  }, [earlier.data, later.data, t, text]);
  return {
    allowed,
    // The one that is still missing, or failed.
    query: earlier.data ? later : earlier,
    groups,
    heads: [text.revision(from), text.revision(to)] as [string, string],
  };
}
