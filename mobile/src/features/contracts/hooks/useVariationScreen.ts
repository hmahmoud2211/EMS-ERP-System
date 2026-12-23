import { useLocalSearchParams } from 'expo-router';

import { useSentRecord } from '@/features/approvals';
import { usePermissions } from '@/permissions';

import { variationsApi } from '../api/contractsApi';
import { AFTER_VARIATION_CHANGE, useVariationQuery } from './useContractQueries';
import { useVariationActions } from './useVariationActions';

/** One variation order: what it changes, who decides on it, and what may be done next. The API
 * shows it to whoever sees its contract, and to whoever is asked to approve it (D-130). */
export function useVariationScreen() {
  const { moduleOn } = usePermissions();
  const { variationId = '' } = useLocalSearchParams<{ variationId: string }>();
  const allowed = moduleOn('contracts');
  const query = useVariationQuery(variationId, allowed);
  const variation = query.data;
  const outcome = useSentRecord({
    record: variation,
    withdraw: ({ id, ...body }, headers) =>
      variationsApi.act(
        { id, contract_id: variation?.contract_id ?? '' },
        'withdraw',
        body,
        headers,
      ),
    refresh: AFTER_VARIATION_CHANGE,
    changer: variation?.can_manage,
  });
  const actions = useVariationActions(variation);
  return {
    allowed,
    query,
    variation,
    outcome: { ...outcome, more: actions.items },
    types: actions.types,
  };
}
