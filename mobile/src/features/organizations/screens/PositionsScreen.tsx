import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { StructureRow } from '../components/StructureRow';
import { usePositionsScreen } from '../hooks/usePositionsScreen';

/** The active organization's job positions. */
export function PositionsScreen() {
  const { t } = useTranslation();
  const screen = usePositionsScreen();
  return (
    <ListScreen
      title={t('organizations.positions.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.positions.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <StructureRow {...screen.row(item)} />}
      empty={{ title: t('organizations.positions.empty'), icon: 'briefcase-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
