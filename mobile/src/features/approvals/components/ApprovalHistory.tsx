import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppCard, AppIcon, type AppIconName, AppText } from '@/components';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import type { ApprovalAction } from '../api/approvalsApi';

const ICONS: Record<ApprovalAction['action'], AppIconName> = {
  submit: 'send-outline',
  resubmit: 'send-outline',
  approve: 'check-circle-outline',
  reject: 'close-circle-outline',
  return: 'undo-variant',
  cancel: 'cancel',
  delegate: 'account-arrow-right-outline',
  reassign: 'account-switch-outline',
  escalate: 'alert-circle-outline',
  comment: 'comment-text-outline',
};

/** Everything done in an approval, the latest last, with the comments people left (D-089). */
export function ApprovalHistory({ actions }: { actions: readonly ApprovalAction[] }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  if (actions.length === 0) return null;
  return (
    <AppCard title={t('approvals.history.title')}>
      {actions.map((action) => (
        <View key={action.id} style={styles.action}>
          <AppIcon name={ICONS[action.action]} size="md" />
          <View style={styles.text}>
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
          </View>
        </View>
      ))}
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  action: { flexDirection: 'row', gap: spacing.md, paddingVertical: spacing.xs },
  text: { flex: 1, gap: spacing.xxs },
}));
