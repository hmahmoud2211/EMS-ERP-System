import type { UseQueryResult } from '@tanstack/react-query';
import type { ReactElement, ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { apiErrorMessage } from '@/api';
import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';
import { ListSkeleton } from './states/ListSkeleton';

/** What a widget waits for: one query, or several as their parts. */
export interface WidgetRequest {
  /** The one request behind the content, instead of the three below; it also says "offline". */
  query?: Pick<UseQueryResult<unknown>, 'data' | 'fetchStatus' | 'error' | 'refetch'>;
  loading?: boolean;
  /** A failed request: the widget says so and offers Retry, the rest of Home stays. */
  error?: unknown;
  onRetry?: () => void;
}

export interface WidgetBodyProps extends WidgetRequest {
  children?: ReactNode;
  /** In the shape of what is on its way; two rows unless it says so. */
  skeleton?: ReactElement;
}

/** A widget's content, or why it isn't there: loading, offline, or an error with Retry. */
export function WidgetBody({ query, children, skeleton, ...several }: WidgetBodyProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const waiting = query !== undefined && query.data === undefined;
  const { loading, error, onRetry } = waiting
    ? { loading: !query.error, error: query.error, onRetry: () => void query.refetch() }
    : several;
  if (waiting && query.fetchStatus === 'paused') {
    return <AppText tone="secondary">{t('states.offlineMessage')}</AppText>;
  }
  if (loading) return skeleton ?? <ListSkeleton rows={2} />;
  if (error === undefined || error === null) return <>{children}</>;
  return (
    <View style={styles.error}>
      <AppText tone="secondary">{apiErrorMessage(error, t)}</AppText>
      {onRetry && <AppButton label={t('actions.retry')} onPress={onRetry} variant="tertiary" />}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  error: { alignItems: 'flex-start', gap: spacing.xs },
}));
