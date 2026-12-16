import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  AppCard,
  DetailRow,
  QueryState,
  RecordStatusRow,
  ScreenContainer,
} from '@/components';

import { useScheduleScreen } from '../hooks/useScheduleScreen';

/** One work schedule: its days, and how it is counted. */
export function WorkScheduleScreen() {
  const { t } = useTranslation();
  const { allowed, query, title, schedule, days, cycle, actions } = useScheduleScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!schedule) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <AppCard>
        <DetailRow label={t('records.fields.code')} value={schedule.code} ltr />
        <RecordStatusRow inactive={schedule.status === 'inactive'} />
        {cycle && (
          <>
            <DetailRow label={t('attendance.schedules.length')} value={cycle.days} />
            <DetailRow label={t('attendance.schedules.startsOn')} value={cycle.startsOn} />
          </>
        )}
        <DetailRow
          label={t('attendance.schedules.timeZone')}
          value={schedule.timezone ?? t('attendance.schedules.ownTimeZone')}
        />
        <DetailRow
          label={t('attendance.schedules.holidays')}
          value={t(
            schedule.follows_holidays
              ? 'attendance.schedules.holidaysOff'
              : 'attendance.schedules.holidaysWorked',
          )}
        />
      </AppCard>
      <AppCard title={t('attendance.schedules.days')}>
        {days.map((day) => (
          <DetailRow key={day.label} {...day} />
        ))}
      </AppCard>
      <ActionList title={t('actions.title')} items={actions} />
    </ScreenContainer>
  );
}
