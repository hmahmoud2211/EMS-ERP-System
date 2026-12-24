import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';
import { useSetUpForm } from '@/hooks/useSetUpForm';

import { categoriesApi } from '../api/catalogueApi';
import { createCategorySchema } from '../schemas/setUpSchemas';
import { EMPTY_CATEGORY, toCategoryBody, toCategoryValues } from '../utils/setUpValues';
import { categories, MANAGE, products, useCatalogueSources } from './useCatalogueQueries';

/** A new category, or one's names, its place in the tree, and its status. */
export function useCategoryFormScreen() {
  const name = useLocalizedName();
  const sources = useCatalogueSources();
  const { record, ...form } = useSetUpForm({
    param: 'categoryId',
    permission: MANAGE,
    api: categoriesApi,
    list: ROUTES.productCategories,
    useRecord: categories.useOne,
    send: { create: categoriesApi.create, update: categoriesApi.update },
    // Products show their category's name.
    refresh: [categories.keys.all, products.keys.all],
    schema: createCategorySchema,
    empty: EMPTY_CATEGORY,
    toValues: toCategoryValues,
    toBody: toCategoryBody,
    apiFields: ['code', 'name_en', 'name_ar', 'parent_id'],
    titles: {
      create: 'inventory.categories.new',
      update: 'inventory.categories.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const parent = categories.useOne(record?.parent_id, form.screen.allowed).data;
  return {
    ...form,
    parents: sources.categories,
    parentLabel: parent ? name(parent.name_en, parent.name_ar) : null,
  };
}
