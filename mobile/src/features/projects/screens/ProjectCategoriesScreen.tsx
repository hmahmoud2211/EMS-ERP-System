import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useCategoriesScreen } from '../hooks/useCategoryScreens';

/** The types of projects the organization runs. */
export function ProjectCategoriesScreen() {
  const { t } = useTranslation();
  const screen = useCategoriesScreen();
  return (
    <ListScreen
      title={t('projects.categories.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('projects.categories.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('projects.categories.empty'), icon: 'shape-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
