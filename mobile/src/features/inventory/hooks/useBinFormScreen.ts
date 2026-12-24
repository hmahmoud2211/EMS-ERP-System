import { useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useSetUpForm } from '@/hooks/useSetUpForm';

import { binsApi } from '../api/stockApi';
import { createBinSchema } from '../schemas/setUpSchemas';
import { type BinBody, EMPTY_BIN, toBinBody, toBinValues } from '../utils/setUpValues';
import { bins, MANAGE_WAREHOUSES } from './useStockQueries';

/** A new bin of a warehouse, or one's code, names, and status. */
export function useBinFormScreen() {
  const { warehouseId = '' } = useLocalSearchParams<{ warehouseId: string }>();
  return useSetUpForm({
    param: 'binId',
    api: binsApi,
    list: ROUTES.warehouses,
    permission: MANAGE_WAREHOUSES,
    useRecord: bins.useOne,
    send: {
      create: ({ names, holds_damaged }: BinBody, headers?: ActionHeaders) =>
        binsApi.create({ ...names, holds_damaged, warehouse_id: warehouseId }, headers),
      update: (id, { names, version }: BinBody & { version: number }) =>
        binsApi.update(id, { ...names, version }),
    },
    refresh: [bins.keys.all],
    schema: createBinSchema,
    empty: EMPTY_BIN,
    toValues: toBinValues,
    toBody: toBinBody,
    apiFields: ['code', 'name_en', 'name_ar', 'holds_damaged'],
    titles: {
      create: 'inventory.bins.new',
      update: 'inventory.bins.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
}
