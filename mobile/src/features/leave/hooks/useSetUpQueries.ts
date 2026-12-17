import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { leavePoliciesApi, leaveSettingsApi, leaveTypesApi } from '../api/setUpApi';
import { AFTER_BALANCE_CHANGE } from './useLeaveQueries';

export const MANAGE_TYPES = 'leave.types.manage';
export const MANAGE_POLICIES = 'leave.policies.manage';

export const leaveTypes = resourceQueries('leave-types', leaveTypesApi);
export const leavePolicies = resourceQueries('leave-policies', leavePoliciesApi);
export const leaveSettingsKey = ['leave-settings'] as const;

/** What a type or a policy touches: the balances follow the rules. */
export const AFTER_RULES_CHANGE = [
  leaveTypes.keys.all,
  leavePolicies.keys.all,
  leaveSettingsKey,
  ...AFTER_BALANCE_CHANGE,
];

export function useLeaveSettingsQuery(enabled: boolean) {
  return useQuery({
    queryKey: leaveSettingsKey,
    queryFn: ({ signal }) => leaveSettingsApi.get(signal),
    enabled,
  });
}
