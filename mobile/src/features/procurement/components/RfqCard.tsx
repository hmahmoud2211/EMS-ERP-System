import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { RfqRead } from '../api/purchasingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** What a request for quotation is for, by when to answer, and which supplier was selected. */
export function RfqCard({ rfq }: { rfq: RfqRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { selection, purchase_request: request } = rfq;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {rfq.title}
      </AppText>
      <LifecycleBadge status={rfq.status} />
      <DetailRow label={t('procurement.rfqs.fields.number')} value={rfq.number} ltr />
      <DetailRow label={t('procurement.rfqs.fields.request')} value={request.number} ltr />
      <DetailRow label={t('procurement.rfqs.fields.respondBy')} value={text.day(rfq.respond_by)} />
      {rfq.sent_at && (
        <DetailRow label={t('procurement.rfqs.fields.sentAt')} value={text.moment(rfq.sent_at)} />
      )}
      {selection && (
        <>
          <DetailRow
            label={t('procurement.rfqs.fields.selected')}
            value={text.named(selection.supplier)}
          />
          <DetailRow
            label={t('procurement.rfqs.fields.selectedBy')}
            value={selection.selected_by?.display_name}
          />
        </>
      )}
      {rfq.cancel_reason && (
        <DetailRow label={t('procurement.rfqs.fields.cancelReason')} value={rfq.cancel_reason} />
      )}
      {rfq.notes && <DetailRow label={t('procurement.rfqs.fields.notes')} value={rfq.notes} />}
    </AppCard>
  );
}
