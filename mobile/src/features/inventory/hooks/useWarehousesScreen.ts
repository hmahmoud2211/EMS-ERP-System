import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useLocalizedName } from '@/localization';

import type { WarehouseRead } from '../api/stockApi';
import { VIEW } from './useCatalogueQueries';
import { MANAGE_WAREHOUSES, warehouses } from './useStockQueries';

/** The warehouses that the user sees: those of the branches they cover. */
export function useWarehousesScreen() {
  const name = useLocalizedName();
  return useRecordList<WarehouseRead>({
    view: VIEW,
    useList: warehouses.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([item.code, name(item.branch.name_en, item.branch.name_ar)]),
      inactive: item.status === 'inactive',
    }),
    open: { permission: VIEW, route: ROUTES.warehouse, param: 'warehouseId' },
    create: {
      permission: MANAGE_WAREHOUSES,
      route: ROUTES.newWarehouse,
      label: 'inventory.warehouses.new',
    },
  });
}
