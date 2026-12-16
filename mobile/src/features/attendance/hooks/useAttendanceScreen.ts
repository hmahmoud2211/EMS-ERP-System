import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { HubSection } from '@/components';
import { ROUTES } from '@/config/routes';
import { useHubSections } from '@/hooks/useHubSections';
import { usePermissions } from '@/permissions';

import { ATTENDANCE_LINKS } from '../constants/attendanceLinks';
import { useIsEmployee } from './useAttendanceQueries';

/** The module's home: one's own day and records, and what the user may see of everyone's. */
export function useAttendanceScreen() {
  const { t } = useTranslation();
  const { moduleOn } = usePermissions();
  const allowed = moduleOn('attendance');
  const employee = useIsEmployee(allowed);
  const { sections } = useHubSections(ATTENDANCE_LINKS);
  // For somebody who is no employee, the same lists only have what others asked for.
  const group = t(employee ? 'attendance.hub.mine' : 'attendance.hub.team');
  const mine: HubSection[] = [
    {
      key: 'days',
      group,
      title: t('attendance.days.mine'),
      icon: 'calendar-check-outline',
      onPress: () => router.push(ROUTES.ownAttendanceDays),
    },
    {
      key: 'corrections',
      group,
      title: t('attendance.corrections.title'),
      icon: 'pencil-outline',
      onPress: () => router.push(ROUTES.attendanceCorrections),
    },
    {
      key: 'overtime',
      group,
      title: t('attendance.overtime.title'),
      icon: 'timer-plus-outline',
      onPress: () => router.push(ROUTES.overtimeRequests),
    },
  ];
  const shown = employee ? mine : sections.length > 0 ? mine.slice(1) : [];
  return { allowed, employee, sections: [...shown, ...sections] };
}
