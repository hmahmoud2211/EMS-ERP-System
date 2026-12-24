import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { QuotationComparison } from '../api/purchasingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** Which supplier was selected, by whom, and why; nothing until then. */
export function SelectionCard({ comparison }: { comparison: QuotationComparison }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { selection, selection_reason: reason } = comparison;
  if (!selection) return null;
  return (
    <AppCard title={t('procurement.compare.selection')}>
      <DetailRow label={t('procurement.suppliers.one')} value={text.named(selection.supplier)} />
      <DetailRow label={t('procurement.compare.by')} value={selection.selected_by?.display_name} />
      <DetailRow label={t('procurement.compare.at')} value={text.moment(selection.selected_at)} />
      <DetailRow label={t('procurement.compare.reason')} value={reason} />
    </AppCard>
  );
}
