import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { resourceQueries } from '@/api';
import { useLocalizedName } from '@/localization';

import { directoryApi, employeesApi } from '../api/employeesApi';

export const employees = resourceQueries('employees', employeesApi);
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
