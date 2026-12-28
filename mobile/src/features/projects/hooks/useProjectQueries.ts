import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { categoriesApi, type MemberRead, projectsApi } from '../api/projectsApi';

/** The grants of the module (PERMISSIONS §4.3, D-135). */
export const VIEW = 'projects.view';
export const CREATE = 'projects.create';
export const UPDATE = 'projects.update';
export const MEMBERS = 'projects.members.manage';
export const CATEGORIES = 'projects.categories.manage';

/** What the documents and the search call a project. */
export const PROJECT = 'projects.project';

export const projects = resourceQueries('projects', projectsApi, { counted: true });
export const categories = resourceQueries('project-categories', categoriesApi);

/** A change of a project, or of who works on it, shows in its list and on its page. */
export const AFTER_PROJECT_CHANGE = [projects.keys.all];

const membersKey = (projectId: string) => [...projects.keys.detail(projectId), 'members'];

/** Who works on a project, in the order they joined. */
export function useMembersQuery(projectId: string, enabled: boolean) {
  return useQuery({
    queryKey: membersKey(projectId),
    queryFn: ({ signal }) => projectsApi.members(projectId, signal),
    enabled: enabled && projectId !== '',
  });
}

/** One of them, from the same answer. */
export function useMemberQuery(projectId: string, memberId: string, enabled: boolean) {
  return useQuery({
    queryKey: membersKey(projectId),
    queryFn: ({ signal }) => projectsApi.members(projectId, signal),
    enabled: enabled && projectId !== '',
    select: (members: MemberRead[]): MemberRead => {
      const found = members.find(({ id }) => id === memberId);
      if (found === undefined) throw new Error('They no longer work on the project.');
      return found;
    },
  });
}
