import { useTranslation } from 'react-i18next';

import { DashboardWidget, StatusBadge } from '@/components';

import { useAttendanceWidget } from '../hooks/useAttendanceWidget';
import { CheckStatus } from './CheckStatus';

/** On Home: where the user stands today. Checking in and out is behind the heading. */
export function AttendanceWidget() {
  const { t } = useTranslation();
  const { query, state, day, today, open } = useAttendanceWidget();
  return (
    <DashboardWidget
      title={t('modules.attendance.title')}
      icon="account-clock-outline"
      onPress={open}
      query={query}
    >
      <CheckStatus state={state} day={day} today={today} />
      {state.kept && (
        <StatusBadge label={t('attendance.check.onDevice')} tone="warning" icon="sync" />
      )}
    </DashboardWidget>
  );
}
