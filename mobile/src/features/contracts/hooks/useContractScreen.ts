import { router, useLocalSearchParams } from 'expo-router';

import { type AppRoute, ROUTES } from '@/config/routes';
import { useSentRecord } from '@/features/approvals';
import { usePermissions } from '@/permissions';

import { contractsApi } from '../api/contractsApi';
import { EDITABLE, GUARANTEED } from '../constants/contractLooks';
import { useContractActions } from './useContractActions';
import { AFTER_CONTRACT_CHANGE, contracts, useVariationsQuery } from './useContractQueries';

/** One contract: its terms, milestones, guarantees, variations, and what may be done with it.
 * The API shows it to whoever it is of, whoever covers them, and whoever is asked to approve it
 * (D-130), so the page needs no grant of its own. */
export function useContractScreen() {
  const { moduleOn } = usePermissions();
  const { contractId = '' } = useLocalSearchParams<{ contractId: string }>();
  const allowed = moduleOn('contracts');
  const query = contracts.useOne(contractId, allowed);
  const contract = query.data;
  const variations = useVariationsQuery(contractId, contract !== undefined);
  const outcome = useSentRecord({
    record: contract,
    withdraw: ({ id, ...body }, headers) => contractsApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_CONTRACT_CHANGE,
    changer: contract?.can_update,
  });
  const actions = useContractActions(contract);
  const open = (pathname: AppRoute, params: Record<string, string> = {}) =>
    router.push({ pathname, params: { contractId, ...params } });
  const changes = contract?.can_update === true;
  const status = contract?.status ?? 'draft';
  return {
    allowed,
    query,
    contract,
    milestones:
      changes && EDITABLE.includes(status)
        ? {
            onMilestone: (milestoneId: string) => open(ROUTES.contractMilestone, { milestoneId }),
            onAdd: () => open(ROUTES.newContractMilestone),
          }
        : null,
    guarantees: changes
      ? {
          onGuarantee: (guaranteeId: string) => open(ROUTES.contractGuarantee, { guaranteeId }),
          onAdd: GUARANTEED.includes(status) ? () => open(ROUTES.newContractGuarantee) : null,
        }
      : null,
    variations: {
      variations: variations.data ?? [],
      amendments: contract?.amendments ?? [],
      currency: contract?.currency_code ?? '',
      onVariation: (variationId: string) =>
        router.push({ pathname: ROUTES.variation, params: { variationId } }),
      onAdd: contract?.can_manage_variations ? () => open(ROUTES.newVariation) : null,
    },
    outcome: { ...outcome, more: actions.items },
    types: actions.types,
  };
}
