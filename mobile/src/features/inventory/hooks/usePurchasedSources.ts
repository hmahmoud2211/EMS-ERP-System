import { useMemo } from 'react';

import { joinDetails, useLocalizedName } from '@/localization';

import type { ProductListItem, UnitRead } from '../api/catalogueApi';
import { products, units } from './useCatalogueQueries';
import { type ItemOption, useStockSources } from './useStockSources';

const ACTIVE = { status: 'active' } as const;

/** What the purchasing module picks from: products of any kind, as services are purchased too, the
 * units that something else is counted in, and warehouses. */
export function usePurchasedSources() {
  const name = useLocalizedName();
  const { warehouses } = useStockSources();
  return useMemo(
    () => ({
      warehouses,
      products: products.source(
        (item): ItemOption<ProductListItem> => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: joinDetails([item.number, item.part_number]),
          item,
        }),
        ACTIVE,
      ),
      units: units.source(
        (item): ItemOption<UnitRead> => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.code,
          item,
        }),
        ACTIVE,
      ),
    }),
    [name, warehouses],
  );
}
