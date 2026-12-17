import { router, useLocalSearchParams } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useAttendedMinutes } from '@/features/attendance';
import { useToday } from '@/hooks/useToday';
import { usePermissions } from '@/permissions';
import { addDays } from '@/utils/zonedTime';

import { daysOf, totalMinutes } from '../utils/weeks';
import { useOwnWeek } from './useOwnWeek';
import { useTimesheetText } from './useTimesheetText';
import { useWeekActions } from './useWeekActions';

/** One's own week (D-109): its days with their entries, and sending it for approval. */
export function useWeekScreen() {
  const text = useTimesheetText();
  const today = useToday();
  const { moduleOn } = usePermissions();
  const { day = today } = useLocalSearchParams<{ day: string }>();
  const allowed = moduleOn('timesheets');
  const { week, span, query } = useOwnWeek(day, allowed);
  const { startsOn = '', endsOn = '' } = span ?? {};
  const go = (to: string) => router.setParams({ day: to });
  const days = week ? daysOf(startsOn, week.entries) : [];
  const editable = week?.canChange === true;
  const entry = { day: startsOn };
  return {
    allowed,
    query,
    week,
    period: span && {
      title: text.week(startsOn, endsOn),
      onPrevious: () => go(addDays(startsOn, -7)),
      // Nothing can be entered for a week to come.
      onNext: endsOn < today ? () => go(addDays(startsOn, 7)) : undefined,
    },
    summary: { minutes: totalMinutes(week?.entries ?? []), days },
    /** The days to come have nothing to show yet. */
    days: days.filter((each) => each.date <= today || each.entries.length > 0),
    attended: useAttendedMinutes(null, startsOn, endsOn),
    onOpen: editable
      ? (position: number) =>
          router.push({
            pathname: ROUTES.timesheetEntry,
            params: { ...entry, position: String(position) },
          })
      : undefined,
    onAdd: editable
      ? (date: string) =>
          router.push({ pathname: ROUTES.newTimesheetEntry, params: { ...entry, date } })
      : undefined,
    actions: useWeekActions(week),
  };
}
