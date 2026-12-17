import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LeaveRequestItem } from '../api/leaveApi';
import { leaveRequests, ownLeaveRequests, useIsEmployee } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

const LISTS = { mine: ownLeaveRequests, all: leaveRequests };

/** One's own leave, and that of the employees whose leave one may see. */
export function useLeaveRequestsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const { can, moduleOn } = usePermissions();
  const enabled = moduleOn('leave');
  return {
    enabled,
    views: { mine: useIsEmployee(enabled), all: can('leave.view') },
    lists: LISTS,
    describe: (item: LeaveRequestItem, own: boolean) => ({
      title: own ? text.type(item.leave_type) : text.employee(item.employee),
      subtitle: joinDetails([
        !own && text.type(item.leave_type),
        text.span(item),
        format.days(item.days),
      ]),
      meta: joinDetails([item.number, item.origin === 'entry' && t('leave.entries.origin')]),
    }),
    open: (item: LeaveRequestItem) =>
      router.push({ pathname: ROUTES.leaveRequest, params: { leaveRequestId: item.id } }),
    // Without approvals there is nobody to ask.
    create: moduleOn('approvals')
      ? { label: t('leave.requests.new'), onPress: () => router.push(ROUTES.newLeaveRequest) }
      : null,
  };
}
