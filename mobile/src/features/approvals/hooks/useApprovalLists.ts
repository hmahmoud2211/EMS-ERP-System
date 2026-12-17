import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useStatusFilter } from '@/hooks/useStatusFilter';

import type { ApprovalStatus, RequestStatus, TaskStatus } from '../api/approvalsApi';
import { APPROVAL_FILTERS, REQUEST_FILTERS, TASK_FILTERS } from '../utils/approvalStatuses';
import { approvals, approvalTasks, requests } from './useApprovalQueries';

/** One's own requests, searched by number and narrowed by status. */
export function useMyRequests() {
  const search = useListSearch();
  const status = useStatusFilter<RequestStatus>(REQUEST_FILTERS);
  return {
    search,
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    clear: () => {
      search.clear();
      status.clear();
    },
    query: requests.useList(search.term, true, status.filters),
    open: (requestId: string) => router.push({ pathname: ROUTES.request, params: { requestId } }),
  };
}

/** The decisions that wait for the user, the oldest first; or those made already. */
export function useApprovalInbox() {
  const status = useStatusFilter<TaskStatus>(TASK_FILTERS, 'pending');
  const { sort, filters } = useListSort([
    { key: 'oldest', label: 'sort.oldest' },
    { key: 'due', label: 'sort.due', sort: 'due_at' },
    { key: 'newest', label: 'sort.newest', sort: '-created_at' },
  ]);
  return {
    sort,
    filter: status.filter,
    filtered: status.filtered,
    clear: status.clear,
    query: approvalTasks.useList('', true, { ...status.filters, ...filters }),
    open: (taskId: string) => router.push({ pathname: ROUTES.approvalTask, params: { taskId } }),
  };
}

/** Every approval the user oversees (`approvals.requests.view`), whatever it approves. */
export function useAllApprovals() {
  const search = useListSearch();
  const status = useStatusFilter<ApprovalStatus>(APPROVAL_FILTERS);
  return {
    search,
    filter: status.filter,
    filtered: search.filtered || status.filtered,
    clear: () => {
      search.clear();
      status.clear();
    },
    query: approvals.useList(search.term, true, status.filters),
    open: (instanceId: string) =>
      router.push({ pathname: ROUTES.approval, params: { instanceId } }),
  };
}
