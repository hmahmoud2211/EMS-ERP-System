import { resourceApi, type Schema } from '@/api';

export type WorkCalendarRead = Schema<'WorkCalendarRead'>;
export type WorkCalendarCreate = Schema<'WorkCalendarCreate'>;
export type HolidayRead = Schema<'HolidayRead'>;
export type HolidayCreate = Schema<'HolidayCreate'>;

/** The organization's working weeks (D-093). Used only through this feature's hooks. */
export const workCalendarsApi = resourceApi<
  WorkCalendarRead,
  WorkCalendarRead,
  WorkCalendarCreate,
  Schema<'WorkCalendarUpdate'>
>('/work-calendars');

/** One calendar's holidays, the latest first. The API has no page for a single one. */
export const holidaysApi = (calendarId: string) =>
  resourceApi<HolidayRead, HolidayRead, HolidayCreate, Schema<'HolidayUpdate'>>(
    `/work-calendars/${encodeURIComponent(calendarId)}/holidays`,
    '-starts_on',
  );
