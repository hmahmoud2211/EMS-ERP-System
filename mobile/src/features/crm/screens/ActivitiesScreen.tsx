import { useTranslation } from 'react-i18next';

import { AppTabs, FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useActivitiesScreen } from '../hooks/useActivitiesScreen';

/** What is planned with customers and leads, and what was done. */
export function ActivitiesScreen() {
  const { t } = useTranslation();
  const { list, tabs, filter, empty, row } = useActivitiesScreen();
  return (
    <ListScreen
      {...list}
      title={t('crm.activities.title')}
      searchLabel={t('crm.activities.search')}
      keyExtractor={(activity) => activity.id}
      renderItem={(activity) => {
        const { status, ...item } = row(activity);
        return <ListItem {...item} trailing={status && <LifecycleBadge status={status} />} />;
      }}
      header={
        <>
          <AppTabs {...tabs} />
          <FilterBar {...filter} />
        </>
      }
      empty={{ title: empty, icon: 'calendar-clock-outline' }}
      twoLine
    />
  );
}
