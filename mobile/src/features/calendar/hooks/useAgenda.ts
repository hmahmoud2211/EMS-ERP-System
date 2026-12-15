import { useListSearch } from '@/hooks/useListSearch';
import { useTimeZone } from '@/localization';
import { instantOf, wallTimeOf } from '@/utils/zonedTime';

import { events } from './useCalendarQueries';

/** The events from today on, a page at a time. */
export function useAgenda() {
  const timeZone = useTimeZone();
  const search = useListSearch();
  // From this morning, not from this minute: the list then stays the same all day.
  const { date } = wallTimeOf(new Date(), timeZone);
  const from = instantOf({ date, time: '00:00' }, timeZone);
  return { search, query: events.useList(search.term, true, { ends_at__gte: from }) };
}
