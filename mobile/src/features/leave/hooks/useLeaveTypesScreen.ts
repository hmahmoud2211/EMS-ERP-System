import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails } from '@/localization';

import type { LeaveType } from '../api/setUpApi';
import { useLeaveText } from './useLeaveText';
import { leaveTypes, MANAGE_TYPES } from './useSetUpQueries';

/** The kinds of leave; each opens in its form, for whoever may change them. */
export function useLeaveTypesScreen() {
  const { t } = useTranslation();
  const text = useLeaveText();
  return useRecordList<LeaveType>({
    view: 'leave.view',
    useList: leaveTypes.useList,
    describe: (type) => ({
      title: text.type(type),
      subtitle: joinDetails([
        type.code,
        t(type.is_paid ? 'leave.types.paid' : 'leave.types.unpaid'),
        t(type.has_balance ? 'leave.types.withBalance' : 'leave.types.withoutBalance'),
        t(`leave.types.counts.${type.day_count}`),
      ]),
      inactive: type.status === 'inactive',
    }),
    open: { permission: MANAGE_TYPES, route: ROUTES.leaveType, param: 'leaveTypeId' },
    create: {
      permission: MANAGE_TYPES,
      route: ROUTES.newLeaveType,
      label: 'leave.types.new',
    },
  });
}
