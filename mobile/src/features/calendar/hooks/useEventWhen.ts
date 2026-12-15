import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters, useTimeZone } from '@/localization';

import type { EventListItem } from '../api/calendarApi';
import { eventDays } from '../utils/eventDays';

/**
 * When an event is, in words: "10:00 – 11:00", "All day", or with its days. `day` leaves out the
 * date of an event that is all on one day, for a list under that day's name.
 */
export function useEventWhen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const timeZone = useTimeZone();
  return useCallback(
    (event: EventListItem, { day = false } = {}) => {
      const { first, last } = eventDays(event, timeZone);
      const range = (start: string, end: string) => t('values.range', { start, end });
      if (first !== last) {
        return event.all_day
          ? range(format.calendarDate(first), format.calendarDate(last))
          : range(format.dateTime(event.starts_at), format.dateTime(event.ends_at));
      }
      const time = event.all_day
        ? t('calendar.allDay')
        : range(format.time(event.starts_at), format.time(event.ends_at));
      return day ? time : joinDetails([format.calendarDate(first), time]);
    },
    [t, format, timeZone],
  );
}
