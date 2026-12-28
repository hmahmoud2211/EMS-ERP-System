import { useMemo } from 'react';

import type { ContractListItem } from '../api/contractsApi';
import { contracts } from './useContractQueries';

const toOption = (item: ContractListItem) => ({
  id: item.id,
  label: item.title,
  description: item.number,
});

/** The contracts that are signed and running, by title and number, which a project carries out
 * (D-135). */
export function useActiveContractSource() {
  return useMemo(() => contracts.source(toOption, { status: 'active' }), []);
}

/** "CON-2026-00001 · Pump station SCADA", for a contract chosen elsewhere; null while it loads. */
export function useContractName(contractId: string | null) {
  const { data } = contracts.useOne(contractId, contractId !== null);
  return data ? `${data.number} · ${data.title}` : null;
}
