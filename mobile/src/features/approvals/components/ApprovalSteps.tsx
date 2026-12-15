import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppCard, AppText, LifecycleBadge } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';
import { createStyles } from '@/theme';

import type { ApprovalRead } from '../api/approvalsApi';

/** Who decides at each step of an approval, and what they decided. */
export function ApprovalSteps({ tasks }: { tasks: ApprovalRead['tasks'] }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const styles = useStyles();
  if (tasks.length === 0) return null;
  return (
    <AppCard title={t('approvals.steps.title')}>
      {tasks.map((task) => {
        const titled = task.step_name_en || task.step_name_ar;
        const step = t('approvals.steps.number', { number: task.step_order });
        const when = task.acted_at
          ? format.dateTime(task.acted_at)
          : task.due_at && t('approvals.due', { time: format.dateTime(task.due_at) });
        return (
          <View key={task.id} style={styles.step}>
            <AppText variant="bodyStrong">
              {titled ? name(task.step_name_en, task.step_name_ar) : step}
            </AppText>
            <AppText tone="secondary">
              {task.assignee?.display_name ?? t('approvals.unassigned.nobody')}
            </AppText>
            <LifecycleBadge status={task.status} />
            {when ? (
              <AppText variant="caption" tone="secondary">
                {when}
              </AppText>
            ) : null}
          </View>
        );
      })}
    </AppCard>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  step: { gap: spacing.xxs, paddingVertical: spacing.xs },
}));
