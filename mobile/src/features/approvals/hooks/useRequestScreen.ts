import { useLocalSearchParams } from 'expo-router';

import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { approvals, requests } from './useApprovalQueries';
import { useRequestActions } from './useRequestActions';

/** One of the user's own requests, with its approval's steps and history once submitted. */
export function useRequestScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const { requestId = '' } = useLocalSearchParams<{ requestId: string }>();
  const allowed = can('approvals.requests.create');
  const query = requests.useOne(requestId, allowed);
  const request = query.data;
  const approval = approvals.useOne(request?.approval?.workflow_instance_id, allowed);
  const type = request?.request_type;
  return {
    allowed,
    query,
    request,
    approval: approval.data,
    title: type ? name(type.name_en, type.name_ar) : null,
    actions: useRequestActions(request, approval.data),
  };
}
