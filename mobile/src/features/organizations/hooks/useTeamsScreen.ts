import { useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { useLocalizedName } from '@/localization';

import type { TeamRead } from '../api/structureApi';
import { departments, teams } from './useStructureQueries';

const MANAGE = 'organizations.teams.manage';

/** One department's teams; a team opens in its form. */
export function useTeamsScreen() {
  const name = useLocalizedName();
  const { departmentId = '' } = useLocalSearchParams<{ departmentId: string }>();
  const list = useRecordList<TeamRead>({
    view: 'organizations.view',
    useList: teams.useList,
    filters: { department_id: departmentId },
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: item.code,
      inactive: item.status === 'inactive',
    }),
    open: { permission: MANAGE, route: ROUTES.team, param: 'teamId' },
    create: {
      permission: MANAGE,
      route: ROUTES.newTeam,
      params: { departmentId },
      label: 'organizations.teams.new',
    },
  });
  const department = departments.useOne(departmentId, list.allowed).data;
  return { ...list, department: department ? name(department.name_en, department.name_ar) : null };
}
