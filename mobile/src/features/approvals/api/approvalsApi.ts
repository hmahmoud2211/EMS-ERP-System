import { apiClient, resourceApi, type Schema } from '@/api';

export type RequestListItem = Schema<'GenericRequestListItem'>;
export type RequestRead = Schema<'GenericRequestRead'>;
export type RequestStatus = Schema<'RequestStatus'>;
export type CatalogEntry = Schema<'CatalogEntry'>;
export type CatalogForm = Schema<'CatalogForm'>;
export type TaskListItem = Schema<'TaskListItem'>;
export type TaskRead = Schema<'TaskRead'>;
export type TaskStatus = Schema<'TaskStatus'>;
export type ApprovalSummary = Schema<'InstanceSummary'>;
export type ApprovalRead = Schema<'InstanceRead'>;
export type ApprovalStatus = Schema<'InstanceStatus'>;
export type ApprovalAction = Schema<'ActionRead'>;
export type DelegationRead = Schema<'DelegationRead'>;

type Headers = Record<string, string>;
type Values = RequestRead['values'];

/** One's own requests of the configurable types (D-090), the latest first. Used only through
 * this feature's hooks (Rule §8). */
export const requestsApi = resourceApi<
  RequestListItem,
  RequestRead,
  { request_type_id: string; values: Values },
  { version: number; values: Values }
>('/generic-requests');

/** The request types one may raise, each with its form's published version. */
export const requestCatalogApi = {
  async list(signal?: AbortSignal): Promise<CatalogEntry[]> {
    const { data } = await apiClient.get<Schema<'RequestCatalog'>>('/request-catalog', { signal });
    return data.items;
  },
  async form(id: string, signal?: AbortSignal): Promise<CatalogForm> {
    const url = `/request-catalog/${encodeURIComponent(id)}`;
    const { data } = await apiClient.get<CatalogForm>(url, { signal });
    return data;
  },
};

/** What an approver may do with a task; each takes what its body needs (D-089). */
export type TaskAction =
  | { name: 'approve'; comment: string | null }
  | { name: 'reject' | 'return' | 'comment'; comment: string | null }
  | { name: 'delegate' | 'reassign'; user_id: string; comment: string | null };

/** The approvals inbox: one's own tasks and those delegated to one, the oldest first. */
export const approvalTasksApi = {
  ...resourceApi<TaskListItem, TaskRead, never, never>('/approval-tasks'),
  async pendingCount(signal?: AbortSignal): Promise<number> {
    const url = '/approval-tasks/pending-count';
    const { data } = await apiClient.get<Schema<'PendingCount'>>(url, { signal });
    return data.pending;
  },
  async decide(id: string, { name, ...body }: TaskAction, headers: Headers): Promise<TaskRead> {
    return approvalTasksApi.act(id, name, body, headers);
  },
};

/** Tasks whose step found nobody to decide, for an administrator to assign. */
export const unassignedTasksApi = resourceApi<TaskListItem, TaskListItem, never, never>(
  '/approval-tasks/unassigned',
);

/** Approvals, in progress and over: one for the people in it, the list for oversight (D-096). */
export const approvalsApi = resourceApi<ApprovalSummary, ApprovalRead, never, never>(
  '/workflow-instances',
);

/** Who acts for whom while away: one's own, given and received. */
export const delegationsApi = resourceApi<
  DelegationRead,
  DelegationRead,
  Schema<'DelegationCreate'>,
  never
>('/approval-delegations');
