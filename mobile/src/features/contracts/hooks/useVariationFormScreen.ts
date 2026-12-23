import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { type VariationCreate, type VariationDetail, variationsApi } from '../api/contractsApi';
import { VARIATION_EDITABLE } from '../constants/contractLooks';
import { createVariationSchema, type VariationValues } from '../schemas/contractSchemas';
import { EMPTY_VARIATION, toVariationBody, toVariationValues } from '../utils/variationValues';
import { AFTER_VARIATION_CHANGE, contracts, useVariationQuery } from './useContractQueries';

const FIELDS = Object.keys(EMPTY_VARIATION) as (keyof VariationValues)[];
const MANAGE = 'contracts.variations.manage';

/** A new one opens in the form's place; an edited one is under it. */
function afterSave(variation: VariationDetail, created: boolean) {
  if (!created) return goBack();
  router.replace({ pathname: ROUTES.variation, params: { variationId: variation.id } });
}

/**
 * A variation order raised on an active contract (Workflow G1), or one that is a draft or came
 * back: what it changes in the value and the end, its cost estimate for whoever may see figures,
 * and when the milestone it adds is due.
 */
export function useVariationFormScreen() {
  const params = useLocalSearchParams<{ contractId?: string; variationId?: string }>();
  const existing = useVariationQuery(params.variationId ?? '', params.variationId !== undefined);
  const contractId = params.contractId ?? existing.data?.contract_id ?? '';
  const contract = contracts.useOne(contractId, contractId !== '').data;
  const costs = contract?.can_see_financials === true;
  const { form, record, screen } = useRecordForm({
    param: 'variationId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: useVariationQuery,
    send: {
      create: (body: VariationCreate) => variationsApi.create(contractId, body),
      update: (id: string, body: VariationCreate & { version: number }) =>
        variationsApi.update(contractId, id, body),
    },
    refresh: AFTER_VARIATION_CHANGE,
    schema: createVariationSchema,
    empty: EMPTY_VARIATION,
    toValues: toVariationValues,
    toBody: (values: VariationValues) => toVariationBody(values, costs),
    apiFields: FIELDS,
    titles: {
      create: 'contracts.variations.new',
      update: 'contracts.variations.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && record?.can_manage !== false,
      readOnly: record !== undefined && !VARIATION_EDITABLE.includes(record.status),
    },
    control: form.control,
    costs,
    currency: contract?.currency_code ?? '',
    name: contract ? `${contract.number} · ${contract.title}` : '',
  };
}
