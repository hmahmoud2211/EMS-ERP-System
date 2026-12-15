import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useCategoriesScreen } from '../hooks/useCategoriesScreens';

/** The kinds of documents, each with the retention policy its documents start with. */
export function DocumentCategoriesScreen() {
  const { t } = useTranslation();
  const screen = useCategoriesScreen();
  return (
    <ListScreen
      title={t('documents.categories.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('documents.categories.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('documents.categories.empty'), icon: 'tag-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
