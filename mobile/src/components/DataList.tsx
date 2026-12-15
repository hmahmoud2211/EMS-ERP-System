import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, FlatList, RefreshControl, View } from 'react-native';

import type { InfiniteListQuery } from '@/api';
import { createStyles, useTheme } from '@/theme';

import { AppButton } from './AppButton';
import { AppText } from './AppText';
import { ListSeparator } from './ListSeparator';
import { EmptyState, type EmptyStateProps } from './states/EmptyState';
import { ErrorState } from './states/ErrorState';
import { ListSkeleton } from './states/ListSkeleton';
import { OfflineState } from './states/OfflineState';

/**
 * What a list shows: a cursor-paged query from `useInfiniteListQuery`, or a whole list the API
 * returns at once, given as one page (`hasNextPage: false`).
 */
export type DataListQuery<Item> = Pick<
  InfiniteListQuery<Item>,
  'items' | 'isPending' | 'fetchStatus' | 'isError' | 'error' | 'isRefetching'
> & {
  refetch: () => unknown;
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
  isFetchNextPageError: boolean;
  fetchNextPage: () => unknown;
};

export interface DataListProps<Item> {
  query: DataListQuery<Item>;
  renderItem: (item: Item) => ReactElement;
  keyExtractor: (item: Item) => string;
  /** Stays above every state, such as a SearchBar. */
  header?: ReactElement;
  /** What an empty list says; `filtered` switches to "no results" with a Clear action. */
  empty?: EmptyStateProps;
  filtered?: boolean;
  onClearFilters?: () => void;
  /** The skeleton's shape, matching rows with subtitles. */
  twoLine?: boolean;
  testID?: string;
}

/**
 * A virtualized, server-paged list (Rule §20) with every state (Rule §19): skeleton, error with
 * Retry, empty or no results, pull to refresh, and the next page on reaching the end.
 */
export function DataList<Item>({
  query,
  renderItem,
  keyExtractor,
  header,
  empty,
  filtered = false,
  onClearFilters,
  twoLine,
  testID,
}: DataListProps<Item>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { colors } = useTheme();
  const loadMore = () => {
    if (query.hasNextPage && !query.isFetchingNextPage && !query.isFetchNextPageError) {
      void query.fetchNextPage();
    }
  };
  const retry = () => void query.refetch();
  const placeholder =
    query.isPending && query.fetchStatus === 'paused' ? (
      <OfflineState />
    ) : query.isPending ? (
      <ListSkeleton twoLine={twoLine} />
    ) : query.isError ? (
      <ErrorState error={query.error} onRetry={retry} />
    ) : filtered ? (
      <EmptyState
        variant="noResults"
        action={onClearFilters && { label: t('actions.clearFilters'), onPress: onClearFilters }}
      />
    ) : (
      <EmptyState {...empty} />
    );
  const footer = query.isFetchingNextPage ? (
    <ActivityIndicator color={colors.primary} accessibilityLabel={t('app.loading')} />
  ) : query.isFetchNextPageError ? (
    <View style={styles.footer}>
      <AppText tone="secondary">{t('states.loadMoreFailed')}</AppText>
      <AppButton
        label={t('actions.retry')}
        onPress={() => void query.fetchNextPage()}
        variant="tertiary"
      />
    </View>
  ) : undefined;
  return (
    <FlatList
      testID={testID}
      data={query.items}
      renderItem={({ item }) => renderItem(item)}
      keyExtractor={keyExtractor}
      ListHeaderComponent={header}
      ListEmptyComponent={placeholder}
      ListFooterComponent={footer}
      ItemSeparatorComponent={ListSeparator}
      onEndReached={loadMore}
      onEndReachedThreshold={0.5}
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
      refreshControl={
        <RefreshControl
          refreshing={query.isRefetching && !query.isFetchingNextPage && !query.isPending}
          onRefresh={retry}
          tintColor={colors.primary}
          colors={[colors.primary]}
        />
      }
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  content: { flexGrow: 1, paddingBottom: spacing.xxl },
  footer: { alignItems: 'center', padding: spacing.md, gap: spacing.xs },
}));
