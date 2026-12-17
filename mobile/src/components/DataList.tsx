import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { RefreshControl, View } from 'react-native';
import Animated from 'react-native-reanimated';

import type { DataListQuery } from '@/api';
import type { ListSearch } from '@/hooks/useListSearch';
import type { ListSort } from '@/hooks/useListSort';
import { RowIconContext } from '@/hooks/rowIcon';
import { useListFrame } from '@/hooks/useScreenFrame';
import { createStyles, useTheme } from '@/theme';

import { ListCard, ListGap } from './ListCard';
import { ListFooter } from './ListFooter';
import { ListSeparator } from './ListSeparator';
import { ListSummary } from './ListSummary';
import { SearchBar } from './SearchBar';
import { EmptyState, type EmptyStateProps } from './states/EmptyState';
import { ErrorState } from './states/ErrorState';
import { ListSkeleton } from './states/ListSkeleton';
import { OfflineState } from './states/OfflineState';

export interface DataListProps<Item> {
  query: DataListQuery<Item>;
  renderItem: (item: Item) => ReactElement;
  keyExtractor: (item: Item) => string;
  /** Stays above every state, under the search box: one element, or several in a fragment. */
  header?: ReactElement;
  /** A search box above the list (`useListSearch`); a search turns "empty" into "no results". */
  search?: ListSearch;
  /** The search box's placeholder and accessible name, such as "Search users". */
  searchLabel?: string;
  /** The order the API answers in, and its other ones (`useListSort`). */
  sort?: ListSort;
  /** What an empty list says, and the icon of its records, which a row without its own shows too;
   * `filtered` switches to "no results" with a Clear action. */
  empty?: EmptyStateProps;
  filtered?: boolean;
  onClearFilters?: () => void;
  /** The skeleton's shape, matching rows with subtitles. */
  twoLine?: boolean;
  /** Rows with a line between them instead of cards, for a sheet, which is a surface already. */
  plain?: boolean;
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
  search,
  searchLabel,
  sort,
  empty,
  filtered = search?.filtered ?? false,
  onClearFilters = search?.clear,
  twoLine,
  plain = false,
  testID,
}: DataListProps<Item>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { colors } = useTheme();
  const frame = useListFrame();
  const loadMore = () => {
    if (query.hasNextPage && !query.isFetchingNextPage && !query.isFetchNextPageError) {
      void query.fetchNextPage();
    }
  };
  const retry = () => void query.refetch();
  const found = query.items.length;
  const total = (found > 0 && query.total) || null;
  // One record, or none, has no order; while the rows load in a new one, the choice stays.
  const order = found > 1 || query.isPending ? sort : undefined;
  const placeholder =
    query.isPending && query.fetchStatus === 'paused' ? (
      <OfflineState />
    ) : query.isPending ? (
      <ListSkeleton twoLine={twoLine} cards={!plain} />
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
  return (
    <RowIconContext value={empty?.icon}>
      <Animated.FlatList
        testID={testID}
        data={query.items}
        renderItem={({ item }) =>
          plain ? renderItem(item) : <ListCard>{renderItem(item)}</ListCard>
        }
        keyExtractor={keyExtractor}
        ListHeaderComponent={
          search || header || total || order ? (
            <View style={styles.header}>
              {search && (
                <SearchBar
                  value={search.search}
                  onChangeText={search.setSearch}
                  placeholder={searchLabel ?? t('forms.search')}
                />
              )}
              {header}
              {(total || order) && <ListSummary total={total} filtered={filtered} sort={order} />}
            </View>
          ) : undefined
        }
        ListEmptyComponent={placeholder}
        ListFooterComponent={<ListFooter query={query} />}
        ItemSeparatorComponent={plain ? ListSeparator : ListGap}
        onEndReached={loadMore}
        onEndReachedThreshold={0.5}
        style={frame.style}
        contentContainerStyle={[styles.content, frame.content]}
        scrollIndicatorInsets={frame.indicator}
        onScroll={frame.onScroll}
        keyboardShouldPersistTaps="handled"
        refreshControl={
          <RefreshControl
            refreshing={query.isRefetching && !query.isFetchingNextPage && !query.isPending}
            onRefresh={retry}
            progressViewOffset={frame.top}
            tintColor={colors.primary}
            colors={[colors.primary]}
          />
        }
      />
    </RowIconContext>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  content: { flexGrow: 1 },
  header: { gap: spacing.md, paddingBottom: spacing.md },
}));
