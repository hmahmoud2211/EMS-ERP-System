import { ROUTES } from '@/config/routes';
import { useSetUpForm } from '@/hooks/useSetUpForm';

import { manufacturersApi } from '../api/catalogueApi';
import { createManufacturerSchema } from '../schemas/setUpSchemas';
import { EMPTY_MANUFACTURER, toManufacturerBody, toManufacturerValues } from '../utils/setUpValues';
import { MANAGE, manufacturers, products } from './useCatalogueQueries';

/** A new manufacturer, or one's names, country, website, and status. */
export function useManufacturerFormScreen() {
  return useSetUpForm({
    param: 'manufacturerId',
    permission: MANAGE,
    api: manufacturersApi,
    list: ROUTES.manufacturers,
    useRecord: manufacturers.useOne,
    send: { create: manufacturersApi.create, update: manufacturersApi.update },
    refresh: [manufacturers.keys.all, products.keys.all],
    schema: createManufacturerSchema,
    empty: EMPTY_MANUFACTURER,
    toValues: toManufacturerValues,
    toBody: toManufacturerBody,
    apiFields: ['code', 'name_en', 'name_ar', 'country_code', 'website'],
    titles: {
      create: 'inventory.manufacturers.new',
      update: 'inventory.manufacturers.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
}
