import { router, useLocalSearchParams } from 'expo-router';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { OVER } from '../constants/projectLooks';
import { useProjectActions } from './useProjectActions';
import { projects, useMembersQuery, VIEW } from './useProjectQueries';

/** One project: where it stands, who works on it, and what may be done with it. */
export function useProjectScreen() {
  const { can } = usePermissions();
  const { projectId = '' } = useLocalSearchParams<{ projectId: string }>();
  const allowed = can(VIEW);
  const query = projects.useOne(projectId, allowed);
  const project = query.data;
  const members = useMembersQuery(projectId, project !== undefined);
  const staffing = project?.can_manage_members === true && !OVER.includes(project.status);
  return {
    allowed,
    query,
    project,
    actions: useProjectActions(project),
    members: {
      query: wholeListQuery(members, members.data ?? []),
      editing: staffing
        ? {
            onAdd: () => router.push({ pathname: ROUTES.newProjectMember, params: { projectId } }),
            onMember: (memberId: string) =>
              router.push({ pathname: ROUTES.projectMember, params: { projectId, memberId } }),
          }
        : null,
    },
  };
}
