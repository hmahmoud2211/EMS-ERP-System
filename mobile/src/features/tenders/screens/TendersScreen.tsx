import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useTendersScreen } from '../hooks/useTendersScreen';

/** RFQs, RFPs, and tenders, found by number, title, or the issuer's reference. */
export function TendersScreen() {
  const { t } = useTranslation();
  const screen = useTendersScreen();
  return (
    <ListScreen
      title={t('tenders.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('tenders.list.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <ListItem
            title={t('tenders.deadlines.upcoming')}
            icon="calendar-clock-outline"
            onPress={screen.deadlines}
          />
          <FilterBar {...screen.filter} />
        </>
      }
      keyExtractor={(tender) => tender.id}
      renderItem={(tender) => {
        const { status, ...row } = screen.row(tender);
        return <ListItem {...row} icon="gavel" trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('tenders.list.empty'), icon: 'gavel' }}
      create={screen.create}
      twoLine
    />
  );
}
