import { useTranslation } from 'react-i18next';

import { AppTabs, FilterBar, ListScreen } from '@/components';

import { AnnouncementRow } from '../components/AnnouncementRow';
import { useAnnouncementsScreen } from '../hooks/useAnnouncementsScreen';

/** What the organization and one's department tell their people. */
export function AnnouncementsScreen() {
  const { t } = useTranslation();
  const { tabs, statuses, row, ...list } = useAnnouncementsScreen();
  return (
    <ListScreen
      {...list}
      title={t('modules.communication.title')}
      searchLabel={t('communication.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <AnnouncementRow {...row(item)} />}
      header={
        <>
          {tabs && <AppTabs {...tabs} />}
          {statuses && <FilterBar {...statuses} />}
        </>
      }
      empty={{ title: t('communication.empty'), icon: 'bullhorn-outline' }}
      twoLine
    />
  );
}
