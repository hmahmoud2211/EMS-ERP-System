import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { DashboardWidget } from '@/components';
import { ROUTES } from '@/config/routes';

import { useWorkedHours } from '../hooks/useWorkedHours';
import { HoursChart } from './HoursChart';

const DAYS = 7;

/** On Home: the user's own hours of the last week, by day. */
export function HoursWidget() {
  const { t } = useTranslation();
  const hours = useWorkedHours(DAYS);
  return (
    <DashboardWidget
      title={t('attendance.hoursChart.title')}
      icon="chart-bar"
      onPress={() => router.push(ROUTES.ownAttendanceDays)}
      query={hours.query}
    >
      <HoursChart hours={hours} />
    </DashboardWidget>
  );
}
