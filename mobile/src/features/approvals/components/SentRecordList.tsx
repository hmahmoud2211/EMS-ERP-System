import { useTranslation } from 'react-i18next';

import {
  type AppIconName,
  AppTabs,
  FilterBar,
  LifecycleBadge,
  ListItem,
  ListScreen,
} from '@/components';

import {
  type SentRecordItem,
  type SentRecordListOptions,
  useSentRecordList,
} from '../hooks/useSentRecordList';

export interface SentRecordListProps<
  Item extends SentRecordItem,
> extends SentRecordListOptions<Item> {
  /** Translated. */
  title: string;
  empty: { title: string; icon: AppIconName };
}

/** A module's records that go through approval, such as leave: one's own, and everybody's for
 * whoever may see them, each with where it stands. */
export function SentRecordList<Item extends SentRecordItem>({
  title,
  empty,
  ...options
}: SentRecordListProps<Item>) {
  const { t } = useTranslation();
  const { tabs, filter, row, ...list } = useSentRecordList(options);
  return (
    <ListScreen
      {...list}
      title={title}
      searchLabel={t('approvals.records.search')}
      header={
        <>
          {tabs.tabs.length > 1 && <AppTabs {...tabs} />}
          <FilterBar {...filter} />
        </>
      }
      keyExtractor={(item) => item.id}
      renderItem={(item) => {
        const { status, ...texts } = row(item);
        return <ListItem {...texts} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={empty}
      twoLine
    />
  );
}
