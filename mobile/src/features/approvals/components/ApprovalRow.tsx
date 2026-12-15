import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { ApprovalSummary } from '../api/approvalsApi';

export interface ApprovalRowProps {
  approval: ApprovalSummary;
  onPress: () => void;
}

/** One approval for whoever oversees them: what it approves, whose, how much, and its status. */
export function ApprovalRow({ approval, onPress }: ApprovalRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const status = useLifecycleLabel();
  const title = name(approval.workflow_name_en, approval.workflow_name_ar);
  const details = [
    approval.reference,
    approval.requester?.display_name,
    approval.amount && format.money(approval.amount.amount, approval.amount.currency),
    format.date(approval.submitted_at),
  ].filter(Boolean);
  return (
    <ListItem
      title={title}
      subtitle={joinDetails(details)}
      trailing={<LifecycleBadge status={approval.status} />}
      accessibilityLabel={[title, ...details, status(approval.status)].join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
