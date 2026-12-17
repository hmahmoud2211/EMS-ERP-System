import { keepPreviousData, useQuery } from '@tanstack/react-query';

import { isNotFound, resourceQueries } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';
import { AFTER_ATTENDANCE_CHANGE } from '@/features/attendance';

import {
  balancesApi,
  fetchOwnBalances,
  leaveCalendarApi,
  type LeavePreviewBody,
  leaveRequestsApi,
  ledgerApi,
  ownLeaveRequestsApi,
  ownLedgerApi,
  previewLeave,
} from '../api/leaveApi';

export const leaveRequests = resourceQueries('leave-requests', leaveRequestsApi);
export const ownLeaveRequests = resourceQueries('own-leave-requests', ownLeaveRequestsApi);
export const balances = resourceQueries('leave-balances', balancesApi, { counted: true });
export const ledger = resourceQueries('leave-ledger', ledgerApi);
export const ownLedger = resourceQueries('own-leave-ledger', ownLedgerApi);
export const leaveCalendar = resourceQueries('leave-calendar', leaveCalendarApi);

/** Balances, and the entries they are the sum of. */
export const AFTER_BALANCE_CHANGE = [balances.keys.all, ledger.keys.all, ownLedger.keys.all];

/** What a leave touches once it is sent, changed, entered, or cancelled: with no step to wait
 * for, it counts at once, and attendance expects nobody. */
export const AFTER_LEAVE_CHANGE = [
  ...AFTER_BALANCE_CHANGE,
  leaveRequests.keys.all,
  ownLeaveRequests.keys.all,
  leaveCalendar.keys.all,
  ...AFTER_ATTENDANCE_CHANGE,
  ...AFTER_APPROVAL_ACTION,
];

/** One's own balances, with what today's policies ask of a leave. */
export function useOwnBalancesQuery(enabled: boolean) {
  return useQuery({
    queryKey: [...balances.keys.all, 'me'],
    queryFn: ({ signal }) => fetchOwnBalances(signal),
    enabled,
  });
}

/** One's own balances, or an employee's. */
export function useBalancesQuery(employeeId: string | null, enabled: boolean) {
  const own = useOwnBalancesQuery(enabled && employeeId === null);
  const theirs = balances.useOne(employeeId, enabled && employeeId !== null);
  return employeeId === null ? own : theirs;
}

/** Whether the user works here themselves: somebody who only runs the system has no leave of
 * their own. Taken for granted until the API says otherwise. */
export function useIsEmployee(enabled: boolean): boolean {
  return !isNotFound(useOwnBalancesQuery(enabled).error);
}

/** What one's own leave would come to; the last answer stays while the next one is worked out. */
export function useLeavePreviewQuery(body: LeavePreviewBody | null) {
  return useQuery({
    queryKey: [...balances.keys.all, 'preview', body],
    queryFn: ({ signal }) => {
      if (body === null) throw new Error('Nothing to preview');
      return previewLeave(body, signal);
    },
    enabled: body !== null,
    placeholderData: keepPreviousData,
    gcTime: 0,
  });
}
