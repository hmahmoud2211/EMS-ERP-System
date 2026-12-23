import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { contractsApi, type MilestoneCreate } from '../api/contractsApi';
import { createMilestoneSchema, type MilestoneValues } from '../schemas/contractSchemas';
import { changedPart } from '../utils/contractParts';
import { EMPTY_MILESTONE, toMilestoneBody, toMilestoneValues } from '../utils/contractValues';
import { AFTER_CONTRACT_CHANGE, contracts, UPDATE, useMilestoneQuery } from './useContractQueries';

const FIELDS: (keyof MilestoneValues)[] = ['title', 'amount', 'due_on'];

/** A part of a contract's value, billed on a day or on an event, while its terms may change. */
export function useMilestoneFormScreen() {
  const { t } = useTranslation();
  const { contractId = '' } = useLocalSearchParams<{ contractId: string }>();
  const contract = contracts.useOne(contractId, contractId !== '').data;
  const { form, record, screen } = useRecordForm({
    param: 'milestoneId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useMilestoneQuery(contractId, id, enabled),
    send: {
      create: async (body: MilestoneCreate) => {
        const changed = await contractsApi.addMilestone(contractId, body);
        return changedPart(changed.milestones, contract?.milestones ?? []);
      },
      update: async (id: string, body: MilestoneCreate & { version: number }) => {
        const changed = await contractsApi.changeMilestone(contractId, id, body);
        return changedPart(changed.milestones, [], id);
      },
    },
    refresh: AFTER_CONTRACT_CHANGE,
    schema: createMilestoneSchema,
    empty: EMPTY_MILESTONE,
    toValues: toMilestoneValues,
    toBody: toMilestoneBody,
    apiFields: FIELDS,
    titles: {
      create: 'contracts.milestones.new',
      update: 'contracts.milestones.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const actions = useDeleteAction({
    send: (id) => contractsApi.removeMilestone(contractId, id),
    refresh: AFTER_CONTRACT_CHANGE,
    record: record ?? null,
    name: record?.title ?? '',
    message: t('contracts.milestones.deleteMessage'),
    onDeleted: () => goBack(),
  });
  return {
    screen: { ...screen, actions },
    control: form.control,
    currency: contract?.currency_code ?? '',
  };
}
