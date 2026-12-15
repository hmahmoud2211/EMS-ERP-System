import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordTree } from '@/hooks/useRecordTree';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import type { TreeRow } from '@/utils/recordTree';

import type { CostCenterRead } from '../api/structureApi';
import { useAllCostCenters } from './useStructureQueries';

/** The cost centers as an outline, searched on the device; changing one needs its own grant. */
export function useCostCentersScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('organizations.view');
  const manages = can('organizations.cost_centers.manage');
  const { search, query, toggle } = useRecordTree(
    useAllCostCenters(allowed),
    (center) => center.parent?.id,
  );
  return {
    allowed,
    search,
    query,
    row: ({ item, depth, hasChildren, expanded }: TreeRow<CostCenterRead>) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: item.status === 'inactive',
      depth,
      expanded,
      toggle: hasChildren ? () => toggle(item.id) : undefined,
      open: manages
        ? () => router.push({ pathname: ROUTES.costCenter, params: { costCenterId: item.id } })
        : undefined,
    }),
    create: manages
      ? {
          label: t('organizations.costCenters.new'),
          onPress: () => router.push(ROUTES.newCostCenter),
        }
      : null,
  };
}
