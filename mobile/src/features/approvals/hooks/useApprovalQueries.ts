import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import {
  approvalsApi,
  approvalTasksApi,
  delegationsApi,
  requestCatalogApi,
  requestsApi,
  unassignedTasksApi,
} from '../api/approvalsApi';

export const requests = resourceQueries('requests', requestsApi);
export const approvalTasks = resourceQueries('approval-tasks', approvalTasksApi);
export const approvalTaskKeys = approvalTasks.keys;
export const approvals = resourceQueries('approvals', approvalsApi);
export const delegations = resourceQueries('approval-delegations', delegationsApi);
export const unassignedTasks = resourceQueries('unassigned-approval-tasks', unassignedTasksApi);

const catalogKeys = { all: ['request-catalog'] as const };

/** Everything a decision, a submission, or a withdrawal changes. */
export const AFTER_APPROVAL_ACTION = [
  requests.keys.all,
  approvalTasks.keys.all,
  unassignedTasks.keys.all,
  approvals.keys.all,
] as const;

/** The request types the user may raise. */
export function useRequestCatalogQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...catalogKeys.all, 'list'],
    queryFn: ({ signal }) => requestCatalogApi.list(signal),
    enabled,
  });
}

/** One request type with its form's published version, for a new request. */
export function useRequestTypeFormQuery(id: string, enabled: boolean) {
  return useQuery({
    queryKey: [...catalogKeys.all, 'form', id],
    queryFn: ({ signal }) => requestCatalogApi.form(id, signal),
    enabled: enabled && id !== '',
  });
}

/** How many tasks wait for the user, for the Requests tab's badge. */
export function usePendingApprovalsQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...approvalTasks.keys.all, 'pending-count'],
    queryFn: ({ signal }) => approvalTasksApi.pendingCount(signal),
    enabled,
  });
}
