import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { resourceQueries } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import { categoriesApi, manufacturersApi, productsApi, unitsApi } from '../api/catalogueApi';

/** The grants of the catalogue (PERMISSIONS §4.4). */
export const VIEW = 'inventory.view';
export const MANAGE = 'inventory.products.manage';

export const products = resourceQueries('inventory-products', productsApi, { counted: true });
export const categories = resourceQueries('inventory-categories', categoriesApi);
export const manufacturers = resourceQueries('inventory-manufacturers', manufacturersApi);
export const units = resourceQueries('inventory-units', unitsApi);

/** The product with this barcode, once there is one to look for. */
export function useBarcodeQuery(code: string, enabled: boolean) {
  return useQuery({
    queryKey: [...products.keys.all, 'barcode', code],
    queryFn: ({ signal }) => productsApi.byBarcode(code, signal),
    enabled: enabled && code !== '',
  });
}

const ACTIVE = { status: 'active' } as const;

/** Categories, manufacturers, and units to pick from: those in use. */
export function useCatalogueSources() {
  const toOption = useRecordOption();
  return useMemo(
    () => ({
      categories: categories.source(toOption, ACTIVE),
      manufacturers: manufacturers.source(toOption, ACTIVE),
      units: units.source(toOption, ACTIVE),
    }),
    [toOption],
  );
}
