import { router } from 'expo-router';
import { useEffect } from 'react';

import { ROUTES } from '@/config/routes';
import {
  useBranchSource,
  useDepartmentSource,
  usePositionSource,
  useTeamSource,
} from '@/features/organizations';
import { USER_SOURCE, useUserQuery } from '@/features/users';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { type EmployeeRead, employeesApi } from '../api/employeesApi';
import { createEmployeeSchema, type EmployeeValues } from '../schemas/employeeFormSchema';
import { EMPTY_EMPLOYEE, toEmployeeBody, toEmployeeValues } from '../utils/employeeValues';
import { directory, employees, useManagerSource } from './useEmployeeQueries';

function afterSave(employee: EmployeeRead, created: boolean) {
  const params = { employeeId: employee.id };
  if (created) router.replace({ pathname: ROUTES.employee, params });
  else if (router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.employee, params });
}

/** A new employee record (`employees.create`), or one's details (`employees.update`). */
export function useEmployeeFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'employeeId',
    permissions: { create: 'employees.create', update: 'employees.update' },
    useRecord: employees.useOne,
    send: { create: employeesApi.create, update: employeesApi.update },
    refresh: [employees.keys.all, directory.keys.all],
    schema: createEmployeeSchema,
    empty: EMPTY_EMPLOYEE,
    toValues: toEmployeeValues,
    toBody: toEmployeeBody,
    apiFields: Object.keys(EMPTY_EMPLOYEE) as (keyof EmployeeValues)[],
    titles: {
      create: 'employees.new',
      update: 'employees.edit',
      created: 'employees.done.created',
      saved: 'employees.done.saved',
    },
    onSaved: afterSave,
  });
  const { control, watch, setValue } = form.form;
  // A team belongs to one department: another department clears it (the API checks too).
  useEffect(() => {
    const watcher = watch((_values, { name: field, type }) => {
      if (field === 'department_id' && type === 'change') setValue('team_id', null);
    });
    return () => watcher.unsubscribe();
  }, [watch, setValue]);
  const departmentId = watch('department_id');
  const record = form.record;
  const linkAccounts = can('users.view');
  const account = useUserQuery(record?.user_id ?? '', linkAccounts && Boolean(record?.user_id));
  const label = (item: { name_en: string | null; name_ar: string | null } | null | undefined) =>
    item ? name(item.name_en, item.name_ar) : null;
  return {
    ...form.screen,
    control,
    sources: {
      branches: useBranchSource(),
      departments: useDepartmentSource(),
      teams: useTeamSource(departmentId),
      positions: usePositionSource(),
      managers: useManagerSource(),
      accounts: linkAccounts ? USER_SOURCE : null,
    },
    labels: {
      branch: label(record?.branch),
      department: label(record?.department),
      team: label(record?.team),
      position: record?.job_position
        ? name(record.job_position.title_en, record.job_position.title_ar)
        : null,
      manager: record?.manager
        ? name(record.manager.full_name_en, record.manager.full_name_ar)
        : null,
      account: account.data?.display_name ?? null,
    },
  };
}
