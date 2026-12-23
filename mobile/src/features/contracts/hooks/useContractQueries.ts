import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';

import { contractsApi, type ContractRead, variationsApi } from '../api/contractsApi';

/** The grants of the module (PERMISSIONS §4.3, D-130). */
export const VIEW = 'contracts.view';
export const CREATE = 'contracts.create';
export const UPDATE = 'contracts.update';

/** What the approval engine, the documents, and the search call a contract and a variation. */
export const CONTRACT = 'contracts.contract';
export const VARIATION = 'contracts.variation';

export const contracts = resourceQueries('contracts', contractsApi, { counted: true });

/** Everything a change of a contract shows in: its list, its page and variations, and the
 * approvals of whoever sent it or decides. */
export const AFTER_CONTRACT_CHANGE = [contracts.keys.all, ...AFTER_APPROVAL_ACTION];

const VARIATIONS = ['contract-variations'] as const;

/** A contract's variations, in the order they were raised. */
export function useVariationsQuery(contractId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...contracts.keys.detail(contractId), 'variations'],
    queryFn: ({ signal }) => variationsApi.list(contractId, signal),
    enabled: enabled && contractId !== '',
  });
}

/** One variation, with its approval. */
export function useVariationQuery(variationId: string, enabled = true) {
  return useQuery({
    queryKey: [...VARIATIONS, variationId],
    queryFn: ({ signal }) => variationsApi.get(variationId, signal),
    enabled: enabled && variationId !== '',
  });
}

/** A variation's change shows in its contract, which an acceptance amends, and in it. */
export const AFTER_VARIATION_CHANGE = [...AFTER_CONTRACT_CHANGE, VARIATIONS];

/** A part of a contract, such as a milestone, from the contract it is in. */
function usePartQuery<Part>(
  contractId: string,
  enabled: boolean,
  pick: (contract: ContractRead) => Part | undefined,
) {
  return useQuery({
    queryKey: contracts.keys.detail(contractId),
    queryFn: ({ signal }) => contractsApi.get(contractId, signal),
    enabled: enabled && contractId !== '',
    select: (contract: ContractRead): Part => {
      const found = pick(contract);
      if (found === undefined) throw new Error('It is gone.');
      return found;
    },
  });
}

export const useMilestoneQuery = (contractId: string, milestoneId: string, enabled: boolean) =>
  usePartQuery(contractId, enabled, ({ milestones }) =>
    milestones.find(({ id }) => id === milestoneId),
  );

export const useGuaranteeQuery = (contractId: string, guaranteeId: string, enabled: boolean) =>
  usePartQuery(contractId, enabled, ({ guarantees }) =>
    guarantees.find(({ id }) => id === guaranteeId),
  );
