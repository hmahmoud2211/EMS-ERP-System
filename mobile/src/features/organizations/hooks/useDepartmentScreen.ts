import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { departmentsApi } from '../api/structureApi';
import { departments } from './useStructureQueries';

function backToTree() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.departments);
}

/** One department: where it sits, its teams, and its status (`organizations.view`). */
export function useDepartmentScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { departmentId = '' } = useLocalSearchParams<{ departmentId: string }>();
  const allowed = can('organizations.view');
  const manage = can('organizations.departments.manage');
  const query = departments.useOne(departmentId, allowed);
  const department = query.data;
  const title = department ? name(department.name_en, department.name_ar) : '';
  const status = useStatusActions({
    api: departmentsApi,
    refresh: departments.keys.all,
    record: department,
    name: title,
    allowed: manage,
    deletable: true,
    onDeleted: backToTree,
  });
  if (!department) return { allowed, query, department: null };
  const params = { departmentId };
  const actions: (ActionItem | false)[] = [
    manage && {
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editDepartment, params }),
    },
    {
      key: 'teams',
      label: t('organizations.departments.teams'),
      icon: 'account-group-outline',
      onPress: () => router.push({ pathname: ROUTES.teams, params }),
    },
  ];
  const { branch, parent, cost_center: center } = department;
  return {
    allowed,
    query,
    department: {
      title,
      code: department.code,
      nameEn: department.name_en,
      nameAr: department.name_ar,
      branch: branch
        ? name(branch.name_en, branch.name_ar)
        : t('organizations.departments.wholeOrganization'),
      parent: parent ? name(parent.name_en, parent.name_ar) : null,
      costCenter: center ? name(center.name_en, center.name_ar) : null,
      inactive: department.status === 'inactive',
      actions: [...actions.filter((action) => action !== false), ...status],
    },
  };
}
