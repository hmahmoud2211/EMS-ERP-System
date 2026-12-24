import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { PurchaseRequestRead } from '../api/purchasingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** What a purchase request is for, who asked, and what it is expected to come to. */
export function RequestCard({ request }: { request: PurchaseRequestRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { estimated_total: total, budget_check: budget, cancel_reason: cancelled } = request;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {request.title}
      </AppText>
      <LifecycleBadge status={request.status} />
      <DetailRow label={t('procurement.requests.fields.number')} value={request.number} ltr />
      <DetailRow
        label={t(`procurement.requests.fields.${request.origin}`)}
        value={text.origin(request)}
      />
      <DetailRow
        label={t('procurement.requests.fields.requestedBy')}
        value={request.requested_by?.display_name}
      />
      <DetailRow
        label={t('procurement.requests.fields.neededBy')}
        value={text.day(request.needed_by)}
      />
      <DetailRow
        label={t('procurement.requests.fields.total')}
        value={total ? text.money(total) : t('procurement.requests.noTotal')}
      />
      {budget && (
        <DetailRow
          label={t('procurement.requests.fields.budget')}
          value={t(`procurement.requests.budgets.${budget}`)}
        />
      )}
      {request.approved_at && (
        <DetailRow
          label={t('procurement.requests.fields.approvedAt')}
          value={text.moment(request.approved_at)}
        />
      )}
      {request.reason && (
        <DetailRow label={t('procurement.requests.fields.reason')} value={request.reason} />
      )}
      {cancelled && (
        <DetailRow label={t('procurement.requests.fields.cancelReason')} value={cancelled} />
      )}
    </AppCard>
  );
}
