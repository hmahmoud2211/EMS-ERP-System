import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useBusinessLocationsScreen } from '../hooks/useBusinessLocationsScreen';

/** The organization's places of work: its offices, plants, and its clients' sites. */
export function BusinessLocationsScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useBusinessLocationsScreen();
  return (
    <ListScreen
      {...list}
      title={t('organizations.businessLocations.title')}
      searchLabel={t('organizations.businessLocations.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{
        title: t('organizations.businessLocations.empty'),
        message: t('organizations.businessLocations.emptyMessage'),
        icon: 'map-marker-radius-outline',
      }}
      twoLine
    />
  );
}
