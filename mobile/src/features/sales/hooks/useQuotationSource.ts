import { useMemo } from 'react';

import { quotations } from './useSalesQueries';

/** The statuses a quotation can be handed in with as a commercial offer (D-129). */
const OFFERABLE = ['approved', 'sent', 'accepted'] as const;

/** A customer's quotations ready to hand in, by title and number, for a tender's offer. */
export function useQuotationSource(customerId: string) {
  return useMemo(
    () =>
      quotations.source((item) => ({ id: item.id, label: item.title, description: item.number }), {
        customer_id: customerId,
        status: OFFERABLE,
      }),
    [customerId],
  );
}
