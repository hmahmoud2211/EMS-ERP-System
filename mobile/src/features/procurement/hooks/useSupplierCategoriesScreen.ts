import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { SupplierCategoryRead } from '../api/suppliersApi';
import { MANAGE_SUPPLIERS, supplierCategories } from './useProcurementQueries';

/** What suppliers are sorted into, such as cables or civil works. */
export function useSupplierCategoriesScreen() {
  const name = useLocalizedName();
  return useRecordList<SupplierCategoryRead>({
    view: MANAGE_SUPPLIERS,
    useList: supplierCategories.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE_SUPPLIERS, route: ROUTES.supplierCategory, param: 'categoryId' },
    create: {
      permission: MANAGE_SUPPLIERS,
      route: ROUTES.newSupplierCategory,
      label: 'procurement.categories.new',
    },
  });
}
