import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionList,
  EmptyState,
  QueryState,
  ScreenContainer,
  SectionHeader,
} from '@/components';

import { DayCard } from '../components/DayCard';
import { StayCards } from '../components/StayCards';
import { useDayScreen } from '../hooks/useDayScreen';

/** One day at work: its plan, what it came to, and every check-in and check-out. */
export function DayScreen() {
  const { t } = useTranslation();
  const screen = useDayScreen();
  const { day, today, title } = screen;
  if (!screen.allowed) return <AccessDeniedScreen title={title} />;
  if (!day) {
    return (
      <ScreenContainer title={title}>
        {screen.missing ? (
          <EmptyState title={t('attendance.days.notEmployed')} icon="calendar-remove-outline" />
        ) : (
          <QueryState query={screen.query} />
        )}
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      {screen.employee && <SectionHeader title={screen.employee} />}
      <DayCard day={day} today={today} />
      <StayCards title={t('attendance.stays.title')} stays={day.attendance?.stays ?? []} />
      <ActionList title={t('actions.title')} items={screen.actions} />
    </ScreenContainer>
  );
}
