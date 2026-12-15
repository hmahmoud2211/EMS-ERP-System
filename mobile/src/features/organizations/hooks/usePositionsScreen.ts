import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { PositionRead } from '../api/structureApi';
import { positions } from './useStructureQueries';

const MANAGE = 'organizations.positions.manage';

/** The active organization's job positions; a position opens in its form. */
export function usePositionsScreen() {
  const name = useLocalizedName();
  return useRecordList<PositionRead>({
    view: 'organizations.view',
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
