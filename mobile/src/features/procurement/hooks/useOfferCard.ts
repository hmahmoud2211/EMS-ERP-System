import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { StatusBadgeProps } from '@/components';
import { ROUTES } from '@/config/routes';

import type { ComparedQuotation, QuotationComparison } from '../api/purchasingApi';
import { useProcurementText } from './useProcurementText';

/** One supplier's quotation as the comparison shows it: what it comes to, what stands out, and what
 * may be done with it. */
export function useOfferCard(
  comparison: QuotationComparison | undefined,
  select: (quotation: ComparedQuotation) => (() => void) | null,
) {
  const { t } = useTranslation();
  const text = useProcurementText();
  return (quotation: ComparedQuotation) => {
    const { id, supplier, total, compared_total: compared } = quotation;
    const name = text.named(supplier);
    const badges: StatusBadgeProps[] = [];
    if (comparison?.selection?.quotation_id === id) {
      badges.push({ label: t('procurement.compare.chosen'), tone: 'accent', icon: 'check-all' });
    }
    if (quotation.is_lowest) {
      badges.push({ label: t('procurement.compare.lowest'), tone: 'success', icon: 'check' });
    }
    if (!quotation.is_complete) {
      badges.push({
        label: t('procurement.compare.incomplete', {
          quoted: text.number(quotation.lines.length),
          all: text.number(comparison?.lines.length ?? 0),
        }),
        tone: 'warning',
        icon: 'alert-circle-outline',
      });
    }
    if (quotation.is_late) {
      badges.push({
        label: t('procurement.compare.late'),
        tone: 'warning',
        icon: 'clock-outline',
      });
    }
    if (quotation.is_expired) {
      badges.push({
        label: t('procurement.compare.expired'),
        tone: 'danger',
        icon: 'timer-sand-complete',
      });
    }
    const onSelect = select(quotation);
    return {
      id,
      name,
      total: text.money(total),
      badges,
      rows: [
        ...(compared && comparison?.currency_code && comparison.currency_code !== total.currency
          ? [
              {
                label: t('procurement.compare.compared'),
                value: text.amount(compared, comparison.currency_code),
              },
            ]
          : []),
        {
          label: t('procurement.compare.delivery'),
          value: text.amount(quotation.delivery_cost, total.currency),
        },
        {
          label: t('procurement.compare.leadTime'),
          value: text.days(quotation.lead_time_days),
        },
        {
          label: t('procurement.compare.payment'),
          value: text.days(quotation.payment_terms_days),
        },
        { label: t('procurement.compare.validUntil'), value: text.day(quotation.valid_until) },
        {
          label: t('procurement.compare.approval'),
          value: t(`procurement.suppliers.approval.${quotation.approval_status}`),
        },
        {
          label: t('procurement.compare.score'),
          value: quotation.performance && text.score(quotation.performance),
        },
      ],
      open: {
        label: t('procurement.compare.open'),
        accessibilityLabel: t('procurement.compare.openOf', { name }),
        onPress: () =>
          router.push({ pathname: ROUTES.supplierQuotation, params: { quotationId: id } }),
      },
      select: onSelect && {
        label: t('procurement.compare.select'),
        accessibilityLabel: t('procurement.compare.selectOf', { name }),
        onPress: onSelect,
      },
    };
  };
}
export type OfferCardProps = ReturnType<ReturnType<typeof useOfferCard>>;
