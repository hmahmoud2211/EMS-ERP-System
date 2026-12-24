import { useMemo } from 'react';

import { useRecordOption } from '@/hooks/useRecordOption';
import { useLocalizedName } from '@/localization';

import { purchaseRequests, supplierCategories, suppliers } from './useProcurementQueries';

const ACTIVE = { status: 'active' } as const;

/** Suppliers in use, by name and number, their categories, and what was approved to be purchased,
 * to pick from. */
export function useProcurementSources() {
  const name = useLocalizedName();
  const toOption = useRecordOption();
  return useMemo(
    () => ({
      suppliers: suppliers.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.number,
        }),
        ACTIVE,
      ),
      categories: supplierCategories.source(toOption, ACTIVE),
      approvedRequests: purchaseRequests.source(
        (item) => ({ id: item.id, label: item.title, description: item.number }),
        { status: 'approved' },
      ),
    }),
    [name, toOption],
  );
}
