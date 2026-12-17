import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { resourceQueries } from '@/api';
import { useLocalizedName } from '@/localization';

import { directoryApi, employeesApi } from '../api/employeesApi';

export const employees = resourceQueries('employees', employeesApi, { counted: true });
export const directory = resourceQueries('employee-directory', directoryApi);

export function useReportingLineQuery(id: string, enabled: boolean) {
  return useQuery({
    queryKey: [...directory.keys.detail(id), 'reporting-line'],
    queryFn: ({ signal }) => directoryApi.reportingLine(id, signal),
    enabled: enabled && id !== '',
  });
}

/** Active employees to pick from, such as a manager, by name with their code. */
export function useManagerSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      employees.source(
        (item) => ({
          id: item.id,
          label: name(item.full_name_en, item.full_name_ar),
          description: item.employee_code,
        }),
        { status: 'active' },
      ),
    [name],
  );
}

/** The directory's active employees to pick from, for whoever may read it. */
export function useEmployeeSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      directory.source((item) => ({
        id: item.id,
        label: name(item.full_name_en, item.full_name_ar),
        description: name(item.department.name_en, item.department.name_ar),
      })),
    [name],
  );
}

/** The people who can sign in, by account, such as to hand a task to one: each option's id is
 * the account's. */
export function usePeopleSource() {
  const name = useLocalizedName();
  return useMemo(
    () =>
      directory.source(
        (item) => ({
          id: item.user_id ?? '',
          label: name(item.full_name_en, item.full_name_ar),
          description: name(item.department.name_en, item.department.name_ar),
        }),
        { user_id__isnull: false },
      ),
    [name],
  );
}
