import { useTranslation } from 'react-i18next';

import { ActionList, ListScreen, QueryState, ScreenContainer, SectionHeader } from '@/components';

import { HolidayRow } from '../components/HolidayRow';
import { WorkingWeekCard } from '../components/WorkingWeekCard';
import { useWorkCalendarScreen } from '../hooks/useWorkCalendarScreen';

/** A work calendar: its week, what may be done to it, and its holidays. */
export function WorkCalendarScreen() {
  const { t } = useTranslation();
  const screen = useWorkCalendarScreen();
  if (screen.allowed && !screen.calendar) {
    return (
      <ScreenContainer title={screen.title}>
        <QueryState query={screen.query} />
      </ScreenContainer>
    );
  }
  return (
    <ListScreen
      title={screen.title}
      allowed={screen.allowed}
      query={screen.holidays}
      header={
        <>
          {screen.calendar && <WorkingWeekCard calendar={screen.calendar} />}
          <ActionList title={t('actions.title')} items={screen.actions} />
          <SectionHeader title={t('calendar.holidays.title')} />
        </>
      }
      keyExtractor={(holiday) => holiday.id}
      renderItem={(holiday) => (
        <HolidayRow holiday={holiday} open={screen.openHoliday(holiday.id)} />
      )}
      empty={{ title: t('calendar.holidays.empty'), icon: 'calendar-remove-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
