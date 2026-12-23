import { useMemo } from 'react';

import type { TenderListItem } from '../api/tendersApi';
import { tenders } from './useTenderQueries';

const toOption = (item: TenderListItem) => ({
  id: item.id,
  label: item.title,
  description: item.number,
});

/** The tenders that were won, which a contract is made from (D-130). */
export function useAwardedTenderSource() {
  return useMemo(() => tenders.source(toOption, { status: 'awarded' }), []);
}

/** "TND-2026-00001 · Wastewater plant SCADA", for a tender chosen elsewhere; null while it
 * loads. */
export function useTenderName(tenderId: string | null) {
  const { data } = tenders.useOne(tenderId, tenderId !== null);
  return data ? `${data.number} · ${data.title}` : null;
}
