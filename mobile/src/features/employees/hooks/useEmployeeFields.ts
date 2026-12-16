import { useEffect } from 'react';
import type { UseFormReturn } from 'react-hook-form';

import {
  useBranchSource,
  useDepartmentSource,
  usePositionSource,
  useTeamSource,
} from '@/features/organizations';
import { USER_SOURCE, useUserQuery } from '@/features/users';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { EmployeeRead } from '../api/employeesApi';
import type { EmployeeValues } from '../schemas/employeeFormSchema';
import { useManagerSource } from './useEmployeeQueries';

/** What the employee's fields choose from, and the edited record's choices by name until the
 * pickers load. */
export function useEmployeeFields(form: UseFormReturn<EmployeeValues>, record?: EmployeeRead) {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { control, watch, setValue } = form;
  // A team belongs to one department: another department clears it (the API checks too).
  useEffect(() => {
    const watcher = watch((_values, { name: field, type }) => {
      if (field === 'department_id' && type === 'change') setValue('team_id', null);
    });
    return () => watcher.unsubscribe();
  }, [watch, setValue]);
  const departmentId = watch('department_id');
  const linkAccounts = can('users.view');
  const account = useUserQuery(record?.user_id ?? '', linkAccounts && Boolean(record?.user_id));
  const label = (item: { name_en: string | null; name_ar: string | null } | null | undefined) =>
    item ? name(item.name_en, item.name_ar) : null;
  const position = record?.job_position;
  const manager = record?.manager;
  return {
    control,
    sources: {
      branches: useBranchSource(),
      departments: useDepartmentSource(),
      teams: useTeamSource(departmentId),
      positions: usePositionSource(),
      managers: useManagerSource(),
      /** Null without `users.view`. */
      accounts: linkAccounts ? USER_SOURCE : null,
    },
    labels: {
      branch: label(record?.branch),
      department: label(record?.department),
      team: label(record?.team),
      position: position ? name(position.title_en, position.title_ar) : null,
      manager: manager ? name(manager.full_name_en, manager.full_name_ar) : null,
      account: account.data?.display_name ?? null,
    },
  };
}

export type EmployeeFieldsProps = ReturnType<typeof useEmployeeFields>;
