import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { StructureRow } from '../components/StructureRow';
import { useBranchesScreen } from '../hooks/useBranchesScreen';

/** The active organization's branches. */
export function BranchesScreen() {
  const { t } = useTranslation();
  const screen = useBranchesScreen();
  return (
    <ListScreen
      title={t('organizations.branches.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.branches.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <StructureRow {...screen.row(item)} />}
      empty={{ title: t('organizations.branches.empty'), icon: 'office-building-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
