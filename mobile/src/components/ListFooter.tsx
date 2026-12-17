import { useTranslation } from 'react-i18next';
import { ActivityIndicator, View } from 'react-native';

import type { DataListQuery } from '@/api';
import { createStyles, useTheme } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';

/** The end of a paged list: the next page on its way, or a retry when it didn't come. */
export function ListFooter({ query }: { query: DataListQuery<unknown> }) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { colors } = useTheme();
  if (query.isFetchingNextPage) {
    return <ActivityIndicator color={colors.primary} accessibilityLabel={t('app.loading')} />;
  }
  if (!query.isFetchNextPageError) return null;
  return (
    <View style={styles.failed}>
      <AppText tone="secondary">{t('states.loadMoreFailed')}</AppText>
      <AppButton
        label={t('actions.retry')}
        onPress={() => void query.fetchNextPage()}
        variant="tertiary"
      />
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  failed: { alignItems: 'center', padding: spacing.md, gap: spacing.xs },
}));
