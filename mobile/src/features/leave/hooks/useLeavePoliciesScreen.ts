import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LeavePolicy } from '../api/setUpApi';
import { useLeaveText } from './useLeaveText';
import { usePolicyText } from './usePolicyText';
import { leavePolicies, leaveTypes, MANAGE_POLICIES } from './useSetUpQueries';

/** The rules of the types, the latest first: of all, or of one. */
export function useLeavePoliciesScreen() {
  const { t } = useTranslation();
  const text = useLeaveText();
  const policy = usePolicyText();
  const { can } = usePermissions();
  const allowed = can('leave.view');
  const manages = can(MANAGE_POLICIES);
  const types = leaveTypes.useAll(allowed);
  const [type, setType] = useState<string | null>(null);
  return {
    allowed,
    types: (types.data ?? []).map((each) => ({ value: each.id, label: text.type(each) })),
    type,
    setType,
    query: leavePolicies.useList('', allowed, type === null ? {} : { leave_type_id: type }),
    filtered: type !== null,
    onClearFilters: () => setType(null),
    create: manages
      ? { label: t('leave.policies.new'), onPress: () => router.push(ROUTES.newLeavePolicy) }
      : null,
    row: (item: LeavePolicy) => ({
      title: text.type(item.leave_type),
      subtitle: joinDetails([policy.place(item), ...policy.steps(item)]),
      meta: policy.period(item),
      onPress: manages
        ? () =>
            router.push({
              pathname: ROUTES.leavePolicy,
              params: { leavePolicyId: item.id },
            })
        : undefined,
    }),
  };
}
