import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { TaskListItem } from '../api/approvalsApi';
import { isOverdue } from '../utils/approvalStatuses';

export interface TaskRowProps {
  task: TaskListItem;
  onPress: () => void;
}

/** A decision to make or made: what, whose, how much, and whether it is late. */
export function TaskRow({ task, onPress }: TaskRowProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const label = useLifecycleLabel();
  const { instance } = task;
  const title = name(instance.workflow_name_en, instance.workflow_name_ar);
  const details = [
    instance.reference,
    instance.requester?.display_name,
    instance.amount && format.money(instance.amount.amount, instance.amount.currency),
    task.on_behalf_of && t('approvals.onBehalfOf', { name: task.on_behalf_of.display_name }),
    task.status === 'pending' &&
      task.due_at &&
      t('approvals.due', { time: format.dateTime(task.due_at) }),
  ].filter(Boolean);
  const status = isOverdue(task, new Date()) ? 'overdue' : task.status;
  return (
    <ListItem
      title={title}
      subtitle={joinDetails(details)}
      trailing={<LifecycleBadge status={status} />}
      accessibilityLabel={[title, ...details, label(status)].join(t('app.listSeparator'))}
      onPress={onPress}
    />
  );
}
