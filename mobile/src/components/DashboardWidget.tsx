import type { UseQueryResult } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { apiErrorMessage } from '@/api';
import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppIcon, type AppIconName } from './AppIcon';
import { AppText } from './AppText';
import { ListSkeleton } from './states/ListSkeleton';

export interface DashboardWidgetProps {
  /** Translated; a header, so screen readers can move from widget to widget. */
  title: string;
  icon?: AppIconName;
  /** Opens the screen behind the widget, from its heading. */
  onPress?: () => void;
  /** The one request behind the content, instead of the three below; it also says "offline". */
  query?: Pick<UseQueryResult<unknown>, 'data' | 'fetchStatus' | 'error' | 'refetch'>;
  loading?: boolean;
  /** A failed request: the widget says so and offers Retry, the rest of Home stays. */
  error?: unknown;
  onRetry?: () => void;
  children?: ReactNode;
}

/** One dashboard widget's frame (Rule §4, §19): heading, loading, error with Retry, content. */
export function DashboardWidget({
  title,
  icon,
  onPress,
  query,
  children,
  ...several
}: DashboardWidgetProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const waiting = query !== undefined && query.data === undefined;
  const offline = waiting && query.fetchStatus === 'paused';
  const { loading, error, onRetry } = waiting
    ? { loading: !query.error, error: query.error, onRetry: () => void query.refetch() }
    : several;
  const heading = (
    <>
      {icon && <AppIcon name={icon} />}
      <AppText variant="subtitle" style={styles.title}>
        {title}
      </AppText>
      {onPress && <AppIcon name="chevron-right" />}
    </>
  );
  return (
    <View style={styles.card}>
      {onPress ? (
        <Pressable
          onPress={onPress}
          accessibilityRole="button"
          accessibilityLabel={title}
          style={({ pressed }) => [styles.heading, pressed && styles.pressed]}
        >
          {heading}
        </Pressable>
      ) : (
        <View style={styles.heading} accessible accessibilityRole="header">
          {heading}
        </View>
      )}
      {offline ? (
        <AppText tone="secondary">{t('states.offlineMessage')}</AppText>
      ) : loading ? (
        <ListSkeleton rows={2} />
      ) : error !== undefined && error !== null ? (
        <View style={styles.error}>
          <AppText tone="secondary">{apiErrorMessage(error, t)}</AppText>
          {onRetry && <AppButton label={t('actions.retry')} onPress={onRetry} variant="tertiary" />}
        </View>
      ) : (
        children
      )}
    </View>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, elevation, layout }) => ({
  card: {
    gap: spacing.md,
    padding: spacing.lg,
    borderRadius: radius.lg,
    backgroundColor: colors.surfaceElevated,
    ...elevation.level1,
  },
  heading: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: layout.minTouchTarget,
  },
  pressed: { opacity: layout.opacity.pressed },
  title: { flex: 1 },
  error: { alignItems: 'flex-start', gap: spacing.xs },
}));
