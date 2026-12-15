import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useListSearch } from '@/hooks/useListSearch';

import type { ApprovalStatus, RequestStatus, TaskStatus } from '../api/approvalsApi';
import { APPROVAL_FILTERS, REQUEST_FILTERS, TASK_FILTERS } from '../utils/approvalStatuses';
import { approvals, approvalTasks, requests } from './useApprovalQueries';

/** A list's status chips: the choice goes into the list's query, so the API filters. */
function useStatusFilter<Status extends string>(
  statuses: readonly Status[],
  initial: Status | null = null,
) {
  const { t } = useTranslation();
  const label = useLifecycleLabel();
  const [status, setStatus] = useState<Status | null>(initial);
  return {
    filter: {
      label: t('records.fields.status'),
      options: statuses.map((value) => ({ value, label: label(value) })),
      value: status,
      onChange: setStatus,
    },
    filters: status ? { status } : {},
    filtered: status !== initial,
    clear: () => setStatus(initial),
  };
}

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
  return {
    filter: status.filter,
    filtered: status.filtered,
    clear: status.clear,
    query: approvalTasks.useList('', true, status.filters),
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
