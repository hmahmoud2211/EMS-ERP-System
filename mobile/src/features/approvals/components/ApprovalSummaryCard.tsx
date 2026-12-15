import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, LifecycleBadge } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import type { ApprovalSummary } from '../api/approvalsApi';

export interface ApprovalSummaryCardProps {
  approval: ApprovalSummary;
  /** When the reader's own decision is due, already formatted. */
  due?: string | null;
  /** Whom the reader would decide for, through a delegation. */
  onBehalfOf?: string | null;
}

/** What is being approved, who asked, and where it stands. */
export function ApprovalSummaryCard({ approval, due, onBehalfOf }: ApprovalSummaryCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { amount } = approval;
  return (
    <AppCard title={name(approval.workflow_name_en, approval.workflow_name_ar)}>
      <LifecycleBadge status={approval.status} />
      <DetailRow label={t('approvals.fields.reference')} value={approval.reference} />
      <DetailRow
        label={t('approvals.fields.requester')}
        value={approval.requester?.display_name ?? null}
      />
      {amount && (
        <DetailRow
          label={t('approvals.fields.amount')}
          value={format.money(amount.amount, amount.currency)}
        />
      )}
      <DetailRow
        label={t('approvals.fields.submitted')}
        value={format.dateTime(approval.submitted_at)}
      />
      {approval.completed_at && (
        <DetailRow
          label={t('approvals.fields.completed')}
          value={format.dateTime(approval.completed_at)}
        />
      )}
      {due && <DetailRow label={t('approvals.fields.due')} value={due} />}
      {onBehalfOf && <DetailRow label={t('approvals.fields.onBehalfOf')} value={onBehalfOf} />}
    </AppCard>
  );
}
