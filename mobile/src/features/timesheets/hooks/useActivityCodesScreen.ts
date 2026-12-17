import { ROUTES } from '@/config/routes';
import { useRecordList } from '@/hooks/useRecordList';

import type { ActivityCode } from '../api/setUpApi';
import { activityCodes, MANAGE_ACTIVITIES, VIEW } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

/** What time can be spent on; each opens in its form, for whoever may change them. */
export function useActivityCodesScreen() {
  const text = useTimesheetText();
  return useRecordList<ActivityCode>({
    view: VIEW,
    useList: activityCodes.useList,
    describe: (activity) => ({
      title: text.named(activity),
      subtitle: activity.code,
      inactive: activity.status === 'inactive',
    }),
    open: {
      permission: MANAGE_ACTIVITIES,
      route: ROUTES.activityCode,
      param: 'activityCodeId',
    },
    create: {
      permission: MANAGE_ACTIVITIES,
      route: ROUTES.newActivityCode,
      label: 'timesheets.activities.new',
    },
  });
}
