import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { departmentTree, matchingDepartments, type TreeRow } from '../utils/departmentTree';
import { useAllDepartments } from './useStructureQueries';

/** The departments as an outline (`organizations.view`), searched on the device. */
export function useDepartmentsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('organizations.view');
  const search = useListSearch();
  const query = useAllDepartments(allowed);
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(new Set());
  const all = query.data ?? [];
  const rows = search.term ? matchingDepartments(all, search.term) : departmentTree(all, collapsed);
  const toggle = (id: string) =>
    setCollapsed((current) => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  return {
    allowed,
    search,
    query: wholeListQuery(query, rows),
    row: ({ department, depth, hasChildren, expanded }: TreeRow) => ({
      title: name(department.name_en, department.name_ar),
      subtitle: department.branch
        ? [department.code, name(department.branch.name_en, department.branch.name_ar)].join(' · ')
        : department.code,
      inactive: department.status === 'inactive',
      depth,
      expanded,
      toggle: hasChildren ? () => toggle(department.id) : undefined,
      open: () =>
        router.push({ pathname: ROUTES.department, params: { departmentId: department.id } }),
    }),
    create: can('organizations.departments.manage')
      ? {
          label: t('organizations.departments.new'),
          onPress: () => router.push(ROUTES.newDepartment),
        }
      : null,
  };
}
