import { useTranslation } from 'react-i18next';

import { ListScreen, RecordTreeRow } from '@/components';

import { useCategoriesScreen } from '../hooks/useSetUpLists';

/** The product categories as an outline: each under its parent, collapsible. */
export function CategoriesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useCategoriesScreen();
  return (
    <ListScreen
      {...list}
      title={t('inventory.categories.title')}
      searchLabel={t('inventory.searchSetUp')}
      keyExtractor={({ item }) => item.id}
      renderItem={(node) => <RecordTreeRow {...row(node)} />}
      empty={{ title: t('inventory.categories.empty'), icon: 'file-tree-outline' }}
      twoLine
    />
  );
}
