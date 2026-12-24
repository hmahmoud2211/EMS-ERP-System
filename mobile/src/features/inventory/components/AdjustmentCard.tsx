import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { useMomentText } from '@/hooks/useMomentText';

import type { AdjustmentRead } from '../api/stockControlApi';
import { useStockText } from '../hooks/useStockText';

/** Why an adjustment was asked for and by whom, and who decided what. */
export function AdjustmentCard({ adjustment }: { adjustment: AdjustmentRead }) {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { decided_at: decidedAt, decision_note: decision, note } = adjustment;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {t(`inventory.adjustments.reasons.${adjustment.reason}`)}
      </AppText>
      <LifecycleBadge status={adjustment.status} />
      <DetailRow label={t('inventory.operations.number')} value={adjustment.number} ltr />
      <DetailRow label={t('inventory.warehouses.one')} value={text.named(adjustment.warehouse)} />
      <DetailRow
        label={t('inventory.adjustments.askedBy')}
        value={adjustment.requested_by?.display_name}
      />
      <DetailRow label={t('inventory.operations.when')} value={moment(adjustment.created_at)} />
      {note && <DetailRow label={t('inventory.operations.note')} value={note} />}
      {decidedAt && (
        <>
          <DetailRow
            label={t('inventory.adjustments.decidedBy')}
            value={adjustment.decided_by?.display_name}
          />
          <DetailRow label={t('inventory.adjustments.decidedAt')} value={moment(decidedAt)} />
        </>
      )}
      {decision && <DetailRow label={t('inventory.adjustments.decision')} value={decision} />}
    </AppCard>
  );
}
