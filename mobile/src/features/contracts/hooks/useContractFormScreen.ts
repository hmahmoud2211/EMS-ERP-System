import { useOwnerChoice } from '@/features/crm';
import { useRecordForm } from '@/hooks/useRecordForm';

import { contractsApi, type ContractUpdate } from '../api/contractsApi';
import { EDITABLE } from '../constants/contractLooks';
import { type ContractValues, createContractSchema } from '../schemas/contractSchemas';
import { toContractBody, toContractValues } from '../utils/contractValues';
import { AFTER_CONTRACT_CHANGE, contracts, UPDATE } from './useContractQueries';
import { useContractText } from './useContractText';

const EMPTY: ContractValues = {
  title: '',
  owner_user_id: null,
  value: '',
  starts_on: null,
  ends_on: null,
  advance_percent: '0',
  retention_percent: '0',
  warranty_months: '0',
  warranty_remind_days_before: '',
  payment_terms: '',
};
const FIELDS = Object.keys(EMPTY) as (keyof ContractValues)[];

/** A contract's terms while it is a draft or returned (D-130): its value, when it runs, the
 * advance and the retention, the warranty, and the payment terms. Its milestones are on its
 * page. */
export function useContractFormScreen() {
  const text = useContractText();
  const { form, record, screen } = useRecordForm({
    param: 'contractId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: contracts.useOne,
    send: {
      create: () => Promise.reject(new Error('A contract is made from its source.')),
      update: (id: string, body: Omit<ContractUpdate, 'version'> & { version: number }) =>
        contractsApi.update(id, body),
    },
    refresh: AFTER_CONTRACT_CHANGE,
    schema: createContractSchema,
    empty: EMPTY,
    toValues: toContractValues,
    toBody: toContractBody,
    apiFields: FIELDS,
    titles: {
      create: 'contracts.edit',
      update: 'contracts.edit',
      created: 'records.done.saved',
      saved: 'records.done.saved',
    },
  });
  return {
    screen: {
      ...screen,
      allowed: screen.allowed && record?.can_update !== false,
      readOnly: record !== undefined && !EDITABLE.includes(record.status),
    },
    control: form.control,
    owner: useOwnerChoice(UPDATE, record?.owner),
    currency: record?.currency_code ?? '',
    name: record ? `${record.number} · ${text.customer(record)}` : '',
  };
}
export type ContractFormProps = ReturnType<typeof useContractFormScreen>;
