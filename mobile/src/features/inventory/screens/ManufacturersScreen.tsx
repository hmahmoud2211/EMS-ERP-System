import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useManufacturersScreen } from '../hooks/useSetUpLists';

/** The makers that products name. */
export function ManufacturersScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useManufacturersScreen();
  return (
    <ListScreen
      {...list}
      title={t('inventory.manufacturers.title')}
      searchLabel={t('inventory.searchSetUp')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{ title: t('inventory.manufacturers.empty'), icon: 'factory' }}
      twoLine
    />
  );
}
