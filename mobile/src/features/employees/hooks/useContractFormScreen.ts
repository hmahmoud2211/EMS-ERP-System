import { useLocalizedName } from '@/localization';

import { contractsApi } from '../api/profileApi';
import { createContractSchema } from '../schemas/contractSchemas';
import { EMPTY_CONTRACT, toContractBody, toContractValues } from '../utils/contractValues';
import { useEmployeeTab } from './useEmployeeTab';
import { usePartForm } from './usePartForm';
import { afterProfileChange, contractsQuery } from './useProfileQueries';
import { useEmploymentTypeSource } from './useSetupQueries';

/** An employee's contract (`employees.contracts.manage`). */
export function useContractFormScreen() {
  const name = useLocalizedName();
  const { employeeId, back } = useEmployeeTab('contracts');
  const api = contractsApi(employeeId);
  const { control, record, screen } = usePartForm({
    param: 'contractId',
    permission: 'employees.contracts.manage',
    query: contractsQuery(employeeId),
    parts: (contracts) => contracts,
    send: api,
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    schema: createContractSchema,
    empty: EMPTY_CONTRACT,
    toValues: toContractValues,
    toBody: toContractBody,
    titles: { create: 'employees.contracts.new', update: 'employees.contracts.edit' },
    nameOf: ({ employment_type: type }) => name(type.name_en, type.name_ar),
    deleteMessage: 'employees.parts.deleteMessage',
    back,
  });
  const type = record?.employment_type;
  return {
    screen,
    control,
    types: useEmploymentTypeSource(),
    typeLabel: type ? name(type.name_en, type.name_ar) : null,
  };
}
