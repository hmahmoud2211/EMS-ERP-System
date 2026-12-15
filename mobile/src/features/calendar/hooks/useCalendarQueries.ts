import { useQuery } from '@tanstack/react-query';

import { createQueryKeys, fetchAllPages, resourceQueries } from '@/api';
import { useTimeZone } from '@/localization';

import { eventsApi, fetchCalendarDays } from '../api/calendarApi';
import { windowOf } from '../utils/eventDays';

export const events = resourceQueries('calendar-events', eventsApi);
export const calendarDayKeys = createQueryKeys('calendar-days');

/** Every event of some weeks, the earliest first: a month holds tens, not thousands. */
export function useEventsBetweenQuery(from: string, to: string, enabled: boolean) {
  const timeZone = useTimeZone();
  return useQuery({
    queryKey: [...events.keys.lists(), 'between', from, to, timeZone],
    queryFn: ({ signal }) =>
      fetchAllPages(
        (request) => eventsApi.list('', request, { ...windowOf(from, to, timeZone), limit: 100 }),
        signal,
      ),
    enabled,
  });
}

/** Holidays and days off of some weeks. The calendar works without them, so no error shows. */
export function useCalendarDaysQuery(from: string, to: string, enabled: boolean) {
  return useQuery({
    queryKey: calendarDayKeys.list({ from, to }),
    queryFn: ({ signal }) => fetchCalendarDays(from, to, signal),
    enabled,
  });
}
