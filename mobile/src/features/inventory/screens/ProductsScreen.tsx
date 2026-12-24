import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen, RecordPicker } from '@/components';

import { ProductRow } from '../components/ProductRow';
import { useProductsScreen } from '../hooks/useProductsScreen';

/** The products, found by anything written on them, of one kind or of one category. */
export function ProductsScreen() {
  const { t } = useTranslation();
  const screen = useProductsScreen();
  return (
    <ListScreen
      title={t('inventory.products.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('inventory.products.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.kinds} />
          <RecordPicker
            {...screen.category}
            label={t('inventory.products.fields.category')}
            placeholder={t('inventory.products.allCategories')}
            clearable
          />
        </>
      }
      keyExtractor={(product) => product.id}
      renderItem={(product) => <ProductRow {...screen.row(product)} />}
      empty={{ title: t('inventory.products.empty'), icon: 'package-variant-closed' }}
      create={screen.create}
      twoLine
    />
  );
}
