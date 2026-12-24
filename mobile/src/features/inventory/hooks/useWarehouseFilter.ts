import { useState } from 'react';

import { useLocalizedName } from '@/localization';

import { warehouses } from './useStockQueries';
import { useStockSources } from './useStockSources';

interface Chosen {
  id: string;
  label: string | null;
}

/** Narrows a list to one warehouse, which the route may name to begin with, and to one of its bins
 * where the list knows them. */
export function useWarehouseFilter(enabled: boolean, initial = '') {
  const name = useLocalizedName();
  const sources = useStockSources();
  const start = initial === '' ? null : { id: initial, label: null };
  const [warehouse, setWarehouse] = useState<Chosen | null>(start);
  const [bin, setBin] = useState<Chosen | null>(null);
  const named = warehouses.useOne(initial, enabled).data;
  const choose = (option: Chosen | null) => {
    setWarehouse(option);
    setBin(null);
  };
  return {
    warehouse: {
      source: sources.warehouses,
      value: warehouse?.id ?? null,
      valueLabel: warehouse?.label ?? (named && name(named.name_en, named.name_ar)),
      onChange: choose,
    },
    /** Null until a warehouse is chosen. */
    bin: warehouse && {
      source: sources.bins(warehouse.id),
      value: bin?.id ?? null,
      valueLabel: bin?.label,
      onChange: setBin,
    },
    filters: {
      ...(warehouse ? { warehouse_id: warehouse.id } : {}),
      ...(bin ? { location_id: bin.id } : {}),
    },
    filtered: warehouse !== null,
    clear: () => choose(null),
  };
}
