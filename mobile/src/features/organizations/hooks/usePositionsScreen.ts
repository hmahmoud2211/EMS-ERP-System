import { ROUTES } from '@/config/routes';
import { useLocalizedName } from '@/localization';

import type { PositionRead } from '../api/structureApi';
import { positions } from './useStructureQueries';
import { useStructureList } from './useStructureList';

const MANAGE = 'organizations.positions.manage';

/** The active organization's job positions; a position opens in its form. */
export function usePositionsScreen() {
  const name = useLocalizedName();
  return useStructureList<PositionRead>({
    useList: positions.useList,
    describe: (item) => ({
      title: name(item.title_en, item.title_ar),
      subtitle: [
        item.code,
        item.grade,
        item.department && name(item.department.name_en, item.department.name_ar),
      ]
        .filter(Boolean)
        .join(' · '),
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.position, param: 'positionId' },
    create: { permission: MANAGE, route: ROUTES.newPosition, label: 'organizations.positions.new' },
  });
}
