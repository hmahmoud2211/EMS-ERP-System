import { queryOptions, useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { milestonesApi, ownTasksApi, partsApi, tasksApi } from '../api/planApi';
import { projects } from './useProjectQueries';

/** Planning a project: its structure, tasks, and milestones (D-136). Whoever a task is given to
 * moves it on without it. */
export const PLAN = 'projects.tasks.manage';

export const tasks = resourceQueries('project-tasks', tasksApi, { counted: true });
export const ownTasks = resourceQueries('own-project-tasks', ownTasksApi, { counted: true });

/** A task's change shows in both lists, and in its project's progress (D-138). */
export const AFTER_TASK_CHANGE = [tasks.keys.all, ownTasks.keys.all, projects.keys.all];

const planKey = (projectId: string, kind: 'milestones' | 'parts') => [
  ...projects.keys.detail(projectId),
  kind,
];

/** A project's milestones by the day they are due, and its contract's payments. */
export function useMilestonesQuery(projectId: string, enabled = true) {
  return useQuery({
    queryKey: planKey(projectId, 'milestones'),
    queryFn: ({ signal }) => milestonesApi.list(projectId, signal),
    enabled: enabled && projectId !== '',
  });
}

/** One of them, from the same answer. */
export function useMilestoneQuery(projectId: string, milestoneId: string, enabled: boolean) {
  return useQuery({
    queryKey: planKey(projectId, 'milestones'),
    queryFn: ({ signal }) => milestonesApi.list(projectId, signal),
    enabled: enabled && projectId !== '',
    select: ({ items }) => {
      const found = items.find(({ id }) => id === milestoneId);
      if (found === undefined) throw new Error('The milestone is gone.');
      return found;
    },
  });
}

/** The parts of a project's work, each before those under it. */
export const partsQuery = (projectId: string, enabled: boolean) =>
  queryOptions({
    queryKey: planKey(projectId, 'parts'),
    queryFn: ({ signal }) => partsApi.list(projectId, signal),
    enabled: enabled && projectId !== '',
  });

export const usePartsQuery = (projectId: string, enabled = true) =>
  useQuery(partsQuery(projectId, enabled));

/** One of them, from the same answer. */
export function usePartQuery(projectId: string, partId: string, enabled: boolean) {
  return useQuery({
    ...partsQuery(projectId, enabled),
    select: (parts) => {
      const found = parts.find(({ id }) => id === partId);
      if (found === undefined) throw new Error('The part is gone.');
      return found;
    },
  });
}
