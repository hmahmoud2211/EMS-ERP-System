import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordTree } from '@/hooks/useRecordTree';
import { joinDetails, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import type { TreeRow } from '@/utils/recordTree';

import type { DepartmentRead } from '../api/structureApi';
import { departments } from './useStructureQueries';

/** The departments as an outline (`organizations.view`), searched on the device. */
export function useDepartmentsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('organizations.view');
  const { search, query, toggle } = useRecordTree(
    departments.useAll(allowed),
    (department) => department.parent?.id,
  );
  return {
    allowed,
    search,
    query,
    row: ({ item, depth, hasChildren, expanded }: TreeRow<DepartmentRead>) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.branch
        ? joinDetails([item.code, name(item.branch.name_en, item.branch.name_ar)])
        : item.code,
      inactive: item.status === 'inactive',
      depth,
      expanded,
      toggle: hasChildren ? () => toggle(item.id) : undefined,
      open: () => router.push({ pathname: ROUTES.department, params: { departmentId: item.id } }),
    }),
    create: can('organizations.departments.manage')
      ? {
          label: t('organizations.departments.new'),
          onPress: () => router.push(ROUTES.newDepartment),
        }
      : null,
  };
}
