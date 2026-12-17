import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { HubSection } from '@/components';
import { ROUTES } from '@/config/routes';
import { useHubSections } from '@/hooks/useHubSections';
import { usePermissions } from '@/permissions';

import { LEAVE_LINKS } from '../constants/leaveLinks';
import { useIsEmployee, useOwnBalancesQuery } from './useLeaveQueries';

/** The module's home: one's own balances and requests, and what the user may see of everyone's. */
export function useLeaveScreen() {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const allowed = moduleOn('leave');
  const employee = useIsEmployee(allowed);
  const { sections } = useHubSections(LEAVE_LINKS);
  const requests: HubSection = {
    key: 'requests',
    // For somebody who is no employee, the same list only has what others asked for.
    group: t(employee ? 'leave.hub.mine' : 'leave.hub.team'),
    title: t('leave.requests.title'),
    icon: 'clipboard-text-outline',
    onPress: () => router.push(ROUTES.leaveRequests),
  };
  return {
    allowed,
    employee,
    balances: useOwnBalancesQuery(allowed),
    // Without approvals there is nobody to ask.
    ask: employee && moduleOn('approvals') ? () => router.push(ROUTES.newLeaveRequest) : null,
    sections: employee || can('leave.view') ? [requests, ...sections] : sections,
  };
}
