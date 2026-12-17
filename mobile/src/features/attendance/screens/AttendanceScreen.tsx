import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, EmptyState, HubSections, ScreenContainer } from '@/components';

import { CheckCard } from '../components/CheckCard';
import { HoursCard } from '../components/HoursCard';
import { useAttendanceScreen } from '../hooks/useAttendanceScreen';

/** Checking in and out, and the way to everything else in the module. */
export function AttendanceScreen() {
  const { t } = useTranslation();
  const title = t('modules.attendance.title');
  const { allowed, employee, sections } = useAttendanceScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!employee && sections.length === 0) {
    return (
      <ScreenContainer title={title}>
        <EmptyState
          title={t('attendance.noEmployee')}
          message={t('attendance.noEmployeeMessage')}
          icon="account-clock-outline"
        />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      {employee && <CheckCard />}
      {employee && <HoursCard />}
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
