import { useMemo } from 'react';

import { useLocalizedName } from '@/localization';

import { customers, opportunities } from './useCrmQueries';

/** Customers to pick from: those in use, by name and number. */
export function useCustomerSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      customers.source(
        (item) => ({
          id: item.id,
          label: name(item.name_en, item.name_ar),
          description: item.number,
        }),
        { status: 'active' },
      ),
    [name],
  );
}

/** A customer's open opportunities to pick from, by title and number, for a quotation (D-126). */
export function useOpportunitySource(customerId: string | null) {
  return useMemo(
    () =>
      opportunities.source(
        (item) => ({ id: item.id, label: item.title, description: item.number }),
        {
          outcome: 'open',
          customer_id: customerId ?? '',
        },
      ),
    [customerId],
  );
}
