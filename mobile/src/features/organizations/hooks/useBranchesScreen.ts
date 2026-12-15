import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { BranchListItem } from '../api/structureApi';
import { branches } from './useStructureQueries';

const MANAGE = 'organizations.branches.manage';

/** The active organization's branches; a branch opens in its form. */
export function useBranchesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  return useRecordList<BranchListItem>({
    view: 'organizations.view',
    useList: branches.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: [
        item.code,
        item.city,
        item.is_headquarters && t('organizations.branches.headquarters'),
      ]
        .filter(Boolean)
        .join(' · '),
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.branch, param: 'branchId' },
    create: { permission: MANAGE, route: ROUTES.newBranch, label: 'organizations.branches.new' },
  });
}
