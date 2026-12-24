import { ROUTES } from '@/config/routes';
import { useSetUpForm } from '@/hooks/useSetUpForm';

import { supplierCategoriesApi } from '../api/suppliersApi';
import { createSupplierCategorySchema } from '../schemas/supplierSchemas';
import {
  EMPTY_SUPPLIER_CATEGORY,
  toSupplierCategoryBody,
  toSupplierCategoryValues,
} from '../utils/supplierValues';
import { MANAGE_SUPPLIERS, supplierCategories, suppliers } from './useProcurementQueries';

/** A new category of suppliers, or one's code, names, and status. */
export function useSupplierCategoryFormScreen() {
  return useSetUpForm({
    param: 'categoryId',
    permission: MANAGE_SUPPLIERS,
    api: supplierCategoriesApi,
    list: ROUTES.supplierCategories,
    useRecord: supplierCategories.useOne,
    send: { create: supplierCategoriesApi.create, update: supplierCategoriesApi.update },
    refresh: [supplierCategories.keys.all, suppliers.keys.all],
    schema: createSupplierCategorySchema,
    empty: EMPTY_SUPPLIER_CATEGORY,
    toValues: toSupplierCategoryValues,
    toBody: toSupplierCategoryBody,
    apiFields: ['code', 'name_en', 'name_ar'],
    titles: {
      create: 'procurement.categories.new',
      update: 'procurement.categories.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
}
