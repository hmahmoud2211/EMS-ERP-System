import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters } from '@/localization';

import type { LeaveRequestRead } from '../api/leaveApi';
import { useLeaveText } from '../hooks/useLeaveText';

export interface LeaveSummaryCardProps {
  request: LeaveRequestRead;
}

/** A leave: whose, what kind, from when to when, and what it is for where one may know that. */
export function LeaveSummaryCard({ request }: LeaveSummaryCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const { confidential } = request;
  const entered = request.origin === 'entry';
  return (
    <AppCard>
      <LifecycleBadge status={request.status} />
      <DetailRow label={t('leave.fields.employee')} value={text.employee(request.employee)} />
      <DetailRow label={t('leave.fields.type')} value={text.type(request.leave_type)} />
      <DetailRow label={t('leave.fields.when')} value={text.span(request)} />
      <DetailRow label={t('leave.fields.days')} value={format.days(request.days)} />
      {confidential?.reason && (
        <DetailRow label={t('leave.fields.reason')} value={confidential.reason} />
      )}
      <DetailRow
        label={t(entered ? 'leave.entries.enteredAt' : 'approvals.records.askedAt')}
        value={format.dateTime(request.created_at)}
      />
      {request.cancelled_at && (
        <DetailRow
          label={t('leave.fields.cancelledAt')}
          value={format.dateTime(request.cancelled_at)}
        />
      )}
      {confidential?.cancel_reason && (
        <DetailRow label={t('leave.fields.cancelReason')} value={confidential.cancel_reason} />
      )}
    </AppCard>
  );
}
