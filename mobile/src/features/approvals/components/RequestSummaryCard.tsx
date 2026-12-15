import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters } from '@/localization';

import type { RequestRead } from '../api/approvalsApi';

/** One's own request: its number, where it stands, its amount, and its dates. */
export function RequestSummaryCard({ request }: { request: RequestRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { amount } = request;
  return (
    <AppCard>
      <LifecycleBadge status={request.status} />
      <DetailRow
        label={t('approvals.fields.reference')}
        value={request.number ?? t('approvals.noNumber')}
      />
      {amount && (
        <DetailRow
          label={t('approvals.fields.amount')}
          value={format.money(amount.amount, amount.currency)}
        />
      )}
      <DetailRow label={t('approvals.fields.created')} value={format.date(request.created_at)} />
      {request.submitted_at && (
        <DetailRow
          label={t('approvals.fields.submitted')}
          value={format.dateTime(request.submitted_at)}
        />
      )}
    </AppCard>
  );
}
