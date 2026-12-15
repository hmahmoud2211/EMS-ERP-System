import { useQuery } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';

import { fetchAllPages, resourceQueries } from '@/api';

import { type HolidayRead, holidaysApi, workCalendarsApi } from '../api/workCalendarsApi';
import { calendarDayKeys } from './useCalendarQueries';

export const workCalendars = resourceQueries('work-calendars', workCalendarsApi);

/** What a change to a calendar or its holidays touches: the months it shades as well. */
export const AFTER_WORK_CALENDAR_CHANGE = [workCalendars.keys.all, calendarDayKeys.all];

/** The calendar the route names. */
export function useWorkCalendarId(): string {
  return useLocalSearchParams<{ workCalendarId: string }>().workCalendarId ?? '';
}

/** Every holiday of a calendar, the latest first: a dozen or so a year. */
function holidaysQuery(calendarId: string) {
  return {
    queryKey: [...workCalendars.keys.detail(calendarId), 'holidays'],
    queryFn: ({ signal }: { signal: AbortSignal }) =>
      fetchAllPages((request) => holidaysApi(calendarId).list('', request, { limit: 100 }), signal),
  };
}

export function useHolidaysQuery(calendarId: string, enabled: boolean) {
  return useQuery({ ...holidaysQuery(calendarId), enabled: enabled && calendarId !== '' });
}

/** One holiday, from its calendar's list. */
export function useHolidayQuery(calendarId: string, holidayId: string, enabled: boolean) {
  return useQuery({
    ...holidaysQuery(calendarId),
    enabled,
    select: (holidays): HolidayRead => {
      const holiday = holidays.find(({ id }) => id === holidayId);
      if (!holiday) throw new Error('The holiday is gone.');
      return holiday;
    },
  });
}
