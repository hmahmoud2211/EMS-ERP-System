import { ROUTES } from '@/config/routes';
import { useBranchSource } from '@/features/organizations';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { warehousesApi } from '../api/stockApi';
import { createWarehouseSchema } from '../schemas/setUpSchemas';
import {
  EMPTY_WAREHOUSE,
  toWarehouseBody,
  toWarehouseValues,
  type WarehouseBody,
} from '../utils/setUpValues';
import { products } from './useCatalogueQueries';
import { bins, MANAGE_WAREHOUSES, warehouses } from './useStockQueries';

/** A new warehouse, which starts with one bin, or one's names and address. Taking it out of use is
 * on its page. */
export function useWarehouseFormScreen() {
  const name = useLocalizedName();
  const branches = useBranchSource();
  const { form, record, editing, screen } = useRecordForm({
    param: 'warehouseId',
    permissions: { create: MANAGE_WAREHOUSES, update: MANAGE_WAREHOUSES },
    useRecord: warehouses.useOne,
    send: {
      create: ({ changes, branch_id }: WarehouseBody, headers?: ActionHeaders) =>
        warehousesApi.create({ ...changes, branch_id }, headers),
      update: (id, { changes, version }: WarehouseBody & { version: number }) =>
        warehousesApi.update(id, { ...changes, version }),
    },
    // Bins and a product's stock show the warehouse's name.
    refresh: [warehouses.keys.all, bins.keys.all, products.keys.all],
    schema: createWarehouseSchema,
    empty: EMPTY_WAREHOUSE,
    toValues: toWarehouseValues,
    toBody: toWarehouseBody,
    apiFields: ['code', 'name_en', 'name_ar', 'branch_id', 'address'],
    titles: {
      create: 'inventory.warehouses.new',
      update: 'inventory.warehouses.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: () => goBack(ROUTES.warehouses),
  });
  return {
    screen,
    control: form.control,
    editing,
    branches,
    branchLabel: record ? name(record.branch.name_en, record.branch.name_ar) : null,
  };
}
