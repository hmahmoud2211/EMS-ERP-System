import { useTranslation } from 'react-i18next';

import { ListScreen, RecordTreeRow } from '@/components';

import { useStructureScreen } from '../hooks/useStructureScreens';

/** The parts of a project's work as an outline, each under what it belongs to. */
export function StructureScreen() {
  const { t } = useTranslation();
  const screen = useStructureScreen();
  return (
    <ListScreen
      title={t('projects.structure.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('projects.structure.search')}
      keyExtractor={(row) => row.item.id}
      renderItem={(row) => <RecordTreeRow {...screen.row(row)} />}
      empty={{ title: t('projects.structure.empty'), icon: 'file-tree-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
