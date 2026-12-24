import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useUnitsScreen } from '../hooks/useSetUpLists';

/** The units that products are counted in. */
export function UnitsScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useUnitsScreen();
  return (
    <ListScreen
      {...list}
      title={t('inventory.units.title')}
      searchLabel={t('inventory.searchSetUp')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{ title: t('inventory.units.empty'), icon: 'ruler' }}
      twoLine
    />
  );
}
