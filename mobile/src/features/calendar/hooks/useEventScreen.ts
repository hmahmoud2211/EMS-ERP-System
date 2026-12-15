import { useLocalSearchParams } from 'expo-router';

import { events } from './useCalendarQueries';
import { useEventActions } from './useEventActions';

/** One event. Who sees it depends on its audience (D-093), so the API decides. */
export function useEventScreen() {
  const { eventId = '' } = useLocalSearchParams<{ eventId: string }>();
  const query = events.useOne(eventId);
  return { query, event: query.data, actions: useEventActions(query.data) };
}
