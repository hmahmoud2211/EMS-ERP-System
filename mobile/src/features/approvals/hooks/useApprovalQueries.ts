import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';
import { ownOrderKeys } from '@/features/employee-services';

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
  // An approved request may be something that a department now does.
  ownOrderKeys.all,
] as const;

const GENERIC_REQUEST = 'approvals.generic_request';

/**
 * The request types the user may raise for one kind of record: requests with a form of their own
 * by default, or another module's records, such as documents, which start from their own page.
 */
export function useRequestCatalogQuery(enabled: boolean, entityType = GENERIC_REQUEST) {
  return useQuery({
    queryKey: [...catalogKeys.all, 'list'],
    queryFn: ({ signal }) => requestCatalogApi.list(signal),
    select: (types) => types.filter((type) => type.entity_type === entityType),
    enabled,
  });
}

/** The latest approval of another module's record, for its page. */
export function useApprovalQuery(instanceId: string | null | undefined, enabled: boolean) {
  return approvals.useOne(instanceId, enabled);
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
