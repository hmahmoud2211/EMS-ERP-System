import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useSupplierCategoriesScreen } from '../hooks/useSupplierCategoriesScreen';

/** What suppliers are sorted into. */
export function SupplierCategoriesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useSupplierCategoriesScreen();
  return (
    <ListScreen
      {...list}
      title={t('procurement.categories.title')}
      searchLabel={t('procurement.categories.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{ title: t('procurement.categories.empty'), icon: 'shape-outline' }}
      twoLine
    />
  );
}
