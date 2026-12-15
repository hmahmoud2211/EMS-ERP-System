import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { DirectoryEntry } from '../api/employeesApi';
import { useReportingLineQuery } from './useEmployeeQueries';

/** An employee's managers up the chain and direct reports (`employees.directory.view`). */
export function useReportingLineScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  const allowed = can('employees.directory.view');
  const query = useReportingLineQuery(employeeId, allowed);
  const person = (entry: DirectoryEntry) => ({
    key: entry.id,
    title: name(entry.full_name_en, entry.full_name_ar),
    subtitle: [
      name(entry.department.name_en, entry.department.name_ar),
      entry.job_position && name(entry.job_position.title_en, entry.job_position.title_ar),
    ]
      .filter(Boolean)
      .join(' · '),
    open: () => router.push({ pathname: ROUTES.employee, params: { employeeId: entry.id } }),
  });
  const line = query.data;
  return {
    allowed,
    query,
    line: line && {
      employee: person(line.employee),
      managers: line.managers.map(person),
      reports: line.direct_reports.map(person),
    },
  };
}
