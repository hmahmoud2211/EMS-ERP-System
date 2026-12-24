import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type BinRead, warehousesApi } from '../api/stockApi';
import { VIEW } from './useCatalogueQueries';
import { bins, MANAGE_WAREHOUSES, warehouses } from './useStockQueries';

/** One warehouse with its bins. */
export function useWarehouseScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { warehouseId = '' } = useLocalSearchParams<{ warehouseId: string }>();
  const allowed = can(VIEW);
  const canManage = can(MANAGE_WAREHOUSES);
  const query = warehouses.useOne(warehouseId, allowed);
  const warehouse = query.data;
  const title = warehouse
    ? name(warehouse.name_en, warehouse.name_ar)
    : t('inventory.warehouses.one');
  const status = useStatusActions({
    api: warehousesApi,
    refresh: warehouses.keys.all,
    record: warehouse,
    name: title,
    allowed: canManage,
    deletable: true,
    onDeleted: () => goBack(ROUTES.warehouses),
  });
  const links: ActionItem[] = [
    {
      key: 'stock',
      label: t('inventory.stock.title'),
      icon: 'cube-outline',
      onPress: () => router.push({ pathname: ROUTES.stock, params: { warehouseId } }),
    },
  ];
  const edit: ActionItem = {
    key: 'edit',
    label: t('actions.edit'),
    icon: 'pencil-outline',
    onPress: () => router.push({ pathname: ROUTES.editWarehouse, params: { warehouseId } }),
  };
  return {
    allowed,
    query,
    warehouse,
    title,
    actions: canManage ? [...links, edit, ...status] : links,
    bins: {
      query: bins.useList('', allowed, { warehouse_id: warehouseId }),
      add: canManage && {
        label: t('inventory.bins.new'),
        onPress: () => router.push({ pathname: ROUTES.newBin, params: { warehouseId } }),
      },
      row: (bin: BinRead) => ({
        title: bin.code,
        subtitle: name(bin.name_en, bin.name_ar),
        damaged: bin.holds_damaged,
        inactive: bin.status === 'inactive',
        open: canManage
          ? () => router.push({ pathname: ROUTES.bin, params: { warehouseId, binId: bin.id } })
          : undefined,
      }),
    },
  };
}
export type BinRowText = ReturnType<ReturnType<typeof useWarehouseScreen>['bins']['row']>;
