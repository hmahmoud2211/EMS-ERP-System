import { router } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { joinDetails, useLanguage, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { DirectoryEntry, EmployeeListItem, EmployeeStatus } from '../api/employeesApi';
import { directory, employees } from './useEmployeeQueries';

export interface EmployeeRow {
  id: string;
  title: string;
  subtitle: string;
  /** Shown only when it isn't active. */
  status: EmployeeStatus | null;
  open: () => void;
}

/**
 * The employees (SCREEN_INVENTORY §2): HR's records with codes and status (`employees.view`), or
 * else the directory of active employees (`employees.directory.view`).
 */
export function useEmployeesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const hr = can('employees.view');
  const allowed = hr || can('employees.directory.view');
  const search = useListSearch();
  // Of the records only: the directory has one order, by name.
  const { sort, filters } = useListSort([
    { key: 'code', label: 'sort.code' },
    { key: 'name', label: 'sort.name', sort: `full_name_${useLanguage()}` },
    { key: 'joined', label: 'sort.joined', sort: '-joined_on' },
  ]);
  const records = employees.useList(search.term, hr, filters);
  const entries = directory.useList(search.term, allowed && !hr);
  const items = hr ? records.items : entries.items;
  const rows = useMemo(
    () =>
      items.map((item: EmployeeListItem | DirectoryEntry): EmployeeRow => {
        const placement = [
          name(item.department.name_en, item.department.name_ar),
          item.job_position && name(item.job_position.title_en, item.job_position.title_ar),
        ];
        const record = 'employee_code' in item ? item : null;
        return {
          id: item.id,
          title: name(item.full_name_en, item.full_name_ar),
          subtitle: joinDetails([record?.employee_code, ...placement]),
          status: record && record.status !== 'active' ? record.status : null,
          open: () => router.push({ pathname: ROUTES.employee, params: { employeeId: item.id } }),
        };
      }),
    [items, name],
  );
  return {
    allowed,
    search,
    sort: hr ? sort : undefined,
    searchLabel: t(hr ? 'employees.searchHr' : 'employees.search'),
    query: { ...(hr ? records : entries), items: rows },
    create: can('employees.create')
      ? {
          label: t('employees.new'),
          // With their contract and the rest at once, for whoever may record those too.
          onPress: () =>
            router.push(
              can('employees.contracts.manage') ? ROUTES.onboardEmployee : ROUTES.newEmployee,
            ),
        }
      : null,
  };
}
