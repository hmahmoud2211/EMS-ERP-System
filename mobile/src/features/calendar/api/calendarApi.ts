import { apiClient, resourceApi, type Schema } from '@/api';

export type EventListItem = Schema<'EventListItem'>;
export type EventRead = Schema<'EventRead'>;
export type EventCreate = Schema<'EventCreate'>;
export type EventType = Schema<'CalendarEventType'>;
export type EventVisibility = Schema<'EventVisibility'>;
export type AttendeeRead = Schema<'AttendeeRead'>;
export type AttendeeResponse = Schema<'AttendeeResponse'>;
export type CalendarDay = Schema<'CalendarDay'>;
export type CalendarDays = Schema<'CalendarDays'>;

/** Events (D-093): those the user's calendar shows. Used only through this feature's hooks. */
export const eventsApi = resourceApi<EventListItem, EventRead, EventCreate, Schema<'EventUpdate'>>(
  '/calendar-events',
);

/** What each day is in the user's work calendar: worked, off, or a holiday. Up to 366 days. */
export async function fetchCalendarDays(
  start_date: string,
  end_date: string,
  signal?: AbortSignal,
): Promise<CalendarDays> {
  const params = { start_date, end_date };
  const { data } = await apiClient.get<CalendarDays>('/calendar-days', { params, signal });
  return data;
}
