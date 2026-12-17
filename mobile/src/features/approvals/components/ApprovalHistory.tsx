import { useTranslation } from 'react-i18next';

import { AppCard, type AppIconName, AppText, TimelineItem } from '@/components';
import { useFormatters } from '@/localization';
import type { StatusTone } from '@/theme';

import type { ApprovalAction } from '../api/approvalsApi';

const LOOKS: Record<ApprovalAction['action'], { icon: AppIconName; tone?: StatusTone }> = {
  submit: { icon: 'send-outline' },
  resubmit: { icon: 'send-outline' },
  approve: { icon: 'check-circle-outline', tone: 'success' },
  reject: { icon: 'close-circle-outline', tone: 'danger' },
  return: { icon: 'undo-variant', tone: 'warning' },
  cancel: { icon: 'cancel', tone: 'neutral' },
  delegate: { icon: 'account-arrow-right-outline' },
  reassign: { icon: 'account-switch-outline' },
  escalate: { icon: 'alert-circle-outline', tone: 'warning' },
  comment: { icon: 'comment-text-outline', tone: 'neutral' },
};

/** Everything done in an approval, the latest last, with the comments people left (D-089). */
export function ApprovalHistory({ actions }: { actions: readonly ApprovalAction[] }) {
  const { t } = useTranslation();
  const format = useFormatters();
  if (actions.length === 0) return null;
  return (
    <AppCard title={t('approvals.history.title')}>
      {actions.map((action, index) => (
        <TimelineItem key={action.id} {...LOOKS[action.action]} last={index === actions.length - 1}>
          <AppText variant="bodyStrong">
            {t(`approvals.history.${action.action}`, {
              actor: action.actor?.display_name ?? t('approvals.history.system'),
              target: action.target?.display_name ?? '',
            })}
          </AppText>
          {action.on_behalf_of && (
            <AppText variant="caption" tone="secondary">
              {t('approvals.history.onBehalfOf', { name: action.on_behalf_of.display_name })}
            </AppText>
          )}
          {action.comment && <AppText>{action.comment}</AppText>}
          <AppText variant="caption" tone="secondary">
            {format.dateTime(action.occurred_at)}
          </AppText>
        </TimelineItem>
      ))}
    </AppCard>
  );
}
