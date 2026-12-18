import { Fragment, type ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import type { DataListQuery } from '@/api';
import { createStyles } from '@/theme';

import { AppButton } from './AppButton';
import { AppCard } from './AppCard';
import { AppText } from './AppText';
import { ListGroup } from './ListGroup';
import { SectionHeader } from './SectionHeader';
import { ErrorState } from './states/ErrorState';
import { ListSkeleton } from './states/ListSkeleton';
import { OfflineState } from './states/OfflineState';

export interface RelatedGroupProps<Item> {
  /** Translated. */
  title: string;
  query: DataListQuery<Item>;
  /** Translated: what it says without any. */
  empty: string;
  /** Adds one, for whoever may. `label` is read out, as the button says "Add" alone. */
  add?: { label: string; onPress: () => void } | null | false;
  renderItem: (item: Item, last: boolean) => ReactElement;
  /** The items stand on one card, such as a timeline's, and not as rows with lines between. */
  timeline?: boolean;
}

/** What belongs to a record, on its page: its first ones, and more on asking (Rule §19). */
export function RelatedGroup<Item extends { id: string }>({
  title,
  query,
  empty,
  add,
  renderItem,
  timeline = false,
}: RelatedGroupProps<Item>) {
  const { t } = useTranslation();
  const styles = useStyles();
  const { items } = query;
  const rows = items.map((item, index) => (
    <Fragment key={item.id}>{renderItem(item, index === items.length - 1)}</Fragment>
  ));
  return (
    <View style={styles.group}>
      <SectionHeader
        title={title}
        action={
          add
            ? { label: t('actions.add'), accessibilityLabel: add.label, onPress: add.onPress }
            : undefined
        }
      />
      {items.length === 0 ? (
        <AppCard>
          {query.isPending && query.fetchStatus === 'paused' ? (
            <OfflineState />
          ) : query.isPending ? (
            <ListSkeleton rows={2} />
          ) : query.isError ? (
            <ErrorState error={query.error} onRetry={() => void query.refetch()} />
          ) : (
            <AppText tone="secondary">{empty}</AppText>
          )}
        </AppCard>
      ) : timeline ? (
        <AppCard>{rows}</AppCard>
      ) : (
        <ListGroup>{rows}</ListGroup>
      )}
      {query.hasNextPage && (
        <AppButton
          label={t('actions.showMore')}
          onPress={() => void query.fetchNextPage()}
          loading={query.isFetchingNextPage}
          variant="tertiary"
        />
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  group: { gap: spacing.sm },
}));
