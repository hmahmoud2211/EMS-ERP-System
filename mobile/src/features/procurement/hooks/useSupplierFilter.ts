import { useState } from 'react';

import { suppliers } from './useProcurementQueries';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

interface Chosen {
  id: string;
  label: string | null;
}

/** Narrows a list to one supplier, which the route may name to begin with. */
export function useSupplierFilter(enabled: boolean, initial = '') {
  const text = useProcurementText();
  const sources = useProcurementSources();
  const [supplier, setSupplier] = useState<Chosen | null>(
    initial === '' ? null : { id: initial, label: null },
  );
  const named = suppliers.useOne(initial, enabled).data;
  return {
    picker: {
      source: sources.suppliers,
      value: supplier?.id ?? null,
      valueLabel: supplier?.label ?? (named && text.named(named)),
      onChange: setSupplier,
    },
    filters: supplier ? { supplier_id: supplier.id } : {},
    filtered: supplier !== null,
    clear: () => setSupplier(null),
  };
}
