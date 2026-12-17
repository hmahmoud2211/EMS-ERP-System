import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import { REQUEST_KINDS, type RequestKind } from '../constants/requestKinds';
import {
  corrections,
  overtime,
  ownCorrections,
  ownOvertime,
  useIsEmployee,
} from './useAttendanceQueries';
import { type RequestItem, useRequestText } from './useRequestText';

const LISTS = {
  corrections: { mine: ownCorrections, all: corrections },
  overtime: { mine: ownOvertime, all: overtime },
};

/** The corrections, or the overtime, that the user asked for, and those of the employees whose
 * attendance they may see. */
export function useRequestList(kind: RequestKind) {
  const { t } = useTranslation();
  const text = useRequestText();
  const { can, moduleOn } = usePermissions();
  const enabled = moduleOn('attendance');
  const routes = REQUEST_KINDS[kind];
  return {
    enabled,
    views: { mine: useIsEmployee(enabled), all: can('attendance.view') },
    lists: LISTS[kind],
    describe: (item: RequestItem, own: boolean) => ({
      title: own ? text.date(item) : text.employee(item),
      subtitle: joinDetails([
        !own && text.date(item),
        text.asked(item),
        text.entered(item) && t('attendance.entries.origin'),
      ]),
      meta: item.reason,
    }),
    open: (item: RequestItem) =>
      router.push({ pathname: routes.open, params: { [routes.param]: item.id } }),
    // Without approvals there is nobody to ask.
    create: moduleOn('approvals')
      ? {
          label: t(`attendance.${kind}.new`),
          // A correction is of one day, which is chosen first.
          onPress: () =>
            router.push(kind === 'corrections' ? ROUTES.ownAttendanceDays : routes.create),
        }
      : null,
  };
}
