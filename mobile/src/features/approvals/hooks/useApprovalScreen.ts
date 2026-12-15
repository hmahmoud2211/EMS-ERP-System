import { useLocalSearchParams } from 'expo-router';

import { useLocalizedName } from '@/localization';

import { approvals } from './useApprovalQueries';

/**
 * One approval, read by the people in it and by whoever oversees approvals (D-096). Who that is
 * depends on the approval, so the API decides; someone else gets its "not found".
 */
export function useApprovalScreen() {
  const name = useLocalizedName();
  const { instanceId = '' } = useLocalSearchParams<{ instanceId: string }>();
  const query = approvals.useOne(instanceId);
  const approval = query.data;
  return {
    query,
    approval,
    title: approval ? name(approval.workflow_name_en, approval.workflow_name_ar) : null,
  };
}
