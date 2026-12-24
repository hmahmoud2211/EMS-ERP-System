import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { joinDetails, useLanguage, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ProductListItem } from '../api/catalogueApi';
import { KIND_ICONS, PRODUCT_KINDS } from '../constants/products';
import { MANAGE, products, VIEW } from './useCatalogueQueries';
import { useCategoryFilter } from './useCategoryFilter';
import { useProductViews } from './useProductViews';

/** The catalogue, which is the whole organization's: whoever sees it sees all of it (D-161). */
export function useProductsScreen() {
  const { t } = useTranslation();
  const language = useLanguage();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const views = useProductViews(PRODUCT_KINDS);
  const category = useCategoryFilter(allowed);
  const { sort, filters } = useListSort([
    { key: 'number', label: 'sort.number' },
    { key: 'name', label: 'sort.name', sort: language === 'ar' ? 'name_ar' : 'name_en' },
    { key: 'newest', label: 'sort.newest', sort: '-created_at' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
  ]);
  return {
    allowed,
    search,
    kinds: views.filter,
    category: category.picker,
    filtered: search.filtered || views.filtered || category.filtered,
    clear: () => {
      search.clear();
      views.clear();
      category.clear();
    },
    sort,
    query: products.useList(search.term, allowed, {
      ...views.filters,
      ...category.filters,
      ...filters,
    }),
    row: (product: ProductListItem) => ({
      title: name(product.name_en, product.name_ar),
      subtitle: joinDetails([
        product.number,
        name(product.category.name_en, product.category.name_ar),
      ]),
      meta: joinDetails([
        product.brand ??
          (product.manufacturer &&
            name(product.manufacturer.name_en, product.manufacturer.name_ar)),
        product.model_number,
      ]),
      icon: KIND_ICONS[product.kind],
      inactive: product.status === 'inactive',
      open: () => router.push({ pathname: ROUTES.product, params: { productId: product.id } }),
    }),
    create: can(MANAGE)
      ? { label: t('inventory.products.new'), onPress: () => router.push(ROUTES.newProduct) }
      : null,
  };
}
export type ProductRowText = ReturnType<ReturnType<typeof useProductsScreen>['row']>;
