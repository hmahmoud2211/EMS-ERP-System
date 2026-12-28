import { apiClient, resourceApi, type Schema } from '@/api';

export type TaskListItem = Schema<'ProjectTaskListItem'>;
export type TaskRead = Schema<'ProjectTaskRead'>;
export type TaskSummary = Schema<'ProjectTaskSummary'>;
export type TaskStatus = Schema<'ProjectTaskStatus'>;
export type TaskCreate = Schema<'ProjectTaskCreate'>;
export type TaskUpdate = Schema<'ProjectTaskUpdate'>;
export type PlanMilestones = Schema<'ProjectMilestones'>;
export type MilestoneRead = Schema<'ProjectMilestoneRead'>;
export type MilestoneCreate = Schema<'ProjectMilestoneCreate'>;
export type PaymentRead = Schema<'ContractPayment'>;
export type PartRead = Schema<'WbsElementRead'>;
export type PartCreate = Schema<'WbsElementCreate'>;
export type PartUpdate = Schema<'WbsElementUpdate'>;

const of = (projectId: string, kind: 'tasks' | 'milestones' | 'wbs', id?: string) =>
  `/projects/${encodeURIComponent(projectId)}/${kind}${id ? `/${encodeURIComponent(id)}` : ''}`;

/** The tasks of projects (D-136): read over every project the user sees, and added to one. */
export const tasksApi = {
  ...resourceApi<TaskListItem, TaskRead, TaskCreate, TaskUpdate>('/project-tasks'),
  async add(projectId: string, body: TaskCreate): Promise<TaskRead> {
    const { data } = await apiClient.post<TaskRead>(of(projectId, 'tasks'), body);
    return data;
  },
};

/** Those given to the user: only the list is asked of it. */
export const ownTasksApi = resourceApi<TaskListItem, TaskRead, TaskCreate, TaskUpdate>(
  '/project-tasks/mine',
);

/** A project's milestones, with the payments its contract bills. Every change answers with all of
 * them. */
export const milestonesApi = {
  async list(projectId: string, signal?: AbortSignal): Promise<PlanMilestones> {
    const { data } = await apiClient.get<PlanMilestones>(of(projectId, 'milestones'), { signal });
    return data;
  },
  async add(projectId: string, body: MilestoneCreate): Promise<PlanMilestones> {
    const { data } = await apiClient.post<PlanMilestones>(of(projectId, 'milestones'), body);
    return data;
  },
  async change(
    projectId: string,
    id: string,
    body: MilestoneCreate & { version: number },
  ): Promise<PlanMilestones> {
    const { data } = await apiClient.patch<PlanMilestones>(of(projectId, 'milestones', id), body);
    return data;
  },
  async act(projectId: string, id: string, action: 'reach' | 'reopen', body: { version: number }) {
    const url = `${of(projectId, 'milestones', id)}/actions/${action}`;
    const { data } = await apiClient.post<PlanMilestones>(url, body);
    return data;
  },
  async remove(projectId: string, id: string): Promise<void> {
    await apiClient.delete(of(projectId, 'milestones', id));
  },
};

type Structure = Schema<'WorkBreakdown'>;

/** The work breakdown structure: each part before those under it. Every change answers with all
 * of it. */
export const partsApi = {
  async list(projectId: string, signal?: AbortSignal): Promise<PartRead[]> {
    const { data } = await apiClient.get<Structure>(of(projectId, 'wbs'), { signal });
    return data.items;
  },
  async add(projectId: string, body: PartCreate): Promise<PartRead[]> {
    const { data } = await apiClient.post<Structure>(of(projectId, 'wbs'), body);
    return data.items;
  },
  async change(projectId: string, id: string, body: PartUpdate): Promise<PartRead[]> {
    const { data } = await apiClient.patch<Structure>(of(projectId, 'wbs', id), body);
    return data.items;
  },
  async remove(projectId: string, id: string): Promise<void> {
    await apiClient.delete(of(projectId, 'wbs', id));
  },
};
