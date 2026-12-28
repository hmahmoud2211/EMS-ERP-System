import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppText, IconButton } from '@/components';
import { ROUTES } from '@/config/routes';
import { createStyles } from '@/theme';

import type { TaskListItem } from '../api/planApi';
import { useTaskText } from '../hooks/useTaskText';

export interface TaskCardProps {
  task: TaskListItem;
  /** Offers what may be done with it next; null for whoever may not. */
  onMove: (() => void) | null;
}

/** A task on the board. The button stands beside what opens it, not within, so that a screen
 * reader finds both. */
export function TaskCard({ task, onMove }: TaskCardProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const text = useTaskText();
  const { title } = task;
  const number = text.number(task.task_no);
  const due = text.due(task);
  const people = text.people(task);
  return (
    <View style={styles.card}>
      <Pressable
        onPress={() => router.push({ pathname: ROUTES.projectTask, params: { taskId: task.id } })}
        accessibilityRole="button"
        accessibilityLabel={[title, number, due, people].filter(Boolean).join(', ')}
        style={({ pressed }) => [styles.body, pressed && styles.pressed]}
      >
        <AppText variant="bodyStrong" numberOfLines={3}>
          {title}
        </AppText>
        <AppText variant="caption" tone="secondary">
          {number}
        </AppText>
        {due && (
          <AppText variant="caption" tone={task.overdue ? 'danger' : 'secondary'}>
            {due}
          </AppText>
        )}
      </Pressable>
      <View style={styles.foot}>
        <AppText variant="caption" tone="secondary" numberOfLines={1} style={styles.people}>
          {people || t('projects.tasks.nobody')}
        </AppText>
        {onMove && (
          <IconButton
            icon="swap-horizontal"
            label={t('projects.tasks.moveCard', { title })}
            onPress={onMove}
          />
        )}
      </View>
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  card: {
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.border,
    backgroundColor: colors.surfaceElevated,
  },
  body: { gap: spacing.xs, padding: spacing.md, paddingBottom: spacing.xs },
  pressed: { opacity: layout.opacity.pressed },
  foot: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
    paddingStart: spacing.md,
  },
  people: { flex: 1 },
}));
