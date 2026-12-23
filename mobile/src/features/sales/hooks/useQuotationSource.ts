import { useMemo } from 'react';

import type { QuotationListItem } from '../api/salesApi';
import { quotations } from './useSalesQueries';

/** The statuses a quotation can be handed in with as a commercial offer (D-129). */
const OFFERABLE = ['approved', 'sent', 'accepted'] as const;

const toOption = (item: QuotationListItem) => ({
  id: item.id,
  label: item.title,
  description: item.number,
});

/** A customer's quotations ready to hand in, by title and number, for a tender's offer. */
export function useQuotationSource(customerId: string) {
  return useMemo(
    () => quotations.source(toOption, { customer_id: customerId, status: OFFERABLE }),
    [customerId],
  );
}

/** The quotations their customers accepted, which a contract is made from (D-130). */
export function useAcceptedQuotationSource() {
  return useMemo(() => quotations.source(toOption, { status: 'accepted' }), []);
}

/** "QUO-2026-00001 · Pump station BMS", for a quotation chosen elsewhere; null while it loads. */
export function useQuotationName(quotationId: string | null) {
  const { data } = quotations.useOne(quotationId, quotationId !== null);
  return data ? `${data.number} · ${data.title}` : null;
}
