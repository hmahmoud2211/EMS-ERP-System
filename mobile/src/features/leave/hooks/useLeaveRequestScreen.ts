import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useSentRecord } from '@/features/approvals';
import { usePermissions } from '@/permissions';

import { leaveRequestsApi } from '../api/leaveApi';
import { useLeaveActions } from './useLeaveActions';
import { AFTER_LEAVE_CHANGE, leaveRequests } from './useLeaveQueries';

/** One leave: the API shows it to whoever it is of, to whoever sees their leave, and to whoever
 * is asked to approve it. */
export function useLeaveRequestScreen() {
  const { moduleOn } = usePermissions();
  const { leaveRequestId = '' } = useLocalSearchParams<{ leaveRequestId: string }>();
  const allowed = moduleOn('leave');
  const query = leaveRequests.useOne(leaveRequestId, allowed);
  const request = query.data;
  const outcome = useSentRecord({
    record: request,
    withdraw: ({ id, version, comment }, headers) =>
      leaveRequestsApi.act(id, 'cancel', { version, reason: comment }, headers),
    refresh: AFTER_LEAVE_CHANGE,
    onChange: (id) =>
      router.push({ pathname: ROUTES.editLeaveRequest, params: { leaveRequestId: id } }),
  });
  return { allowed, query, request, outcome, actions: useLeaveActions(request) };
}
