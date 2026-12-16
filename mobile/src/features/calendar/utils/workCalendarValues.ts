import { orNull } from '@/validation/fields';

import type {
  HolidayCreate,
  HolidayRead,
  WorkCalendarCreate,
  WorkCalendarRead,
} from '../api/workCalendarsApi';
import type { HolidayValues, WorkCalendarValues } from '../schemas/workCalendarSchemas';
import { WEEKDAYS } from '@/utils/month';

/** A new calendar: no day is worked until it is switched on (A-003). */
export const EMPTY_WORK_CALENDAR: WorkCalendarValues = {
  name_en: '',
  name_ar: '',
  timezone: '',
  days: WEEKDAYS.map((weekday) => ({ weekday, works: false, start: null, end: null })),
  branches: [],
};

export function toWorkCalendarValues(
  calendar: WorkCalendarRead,
  name: (english: string | null, arabic: string | null) => string,
): WorkCalendarValues {
  return {
    name_en: calendar.name_en ?? '',
    name_ar: calendar.name_ar ?? '',
    timezone: calendar.timezone ?? '',
    days: WEEKDAYS.map((weekday) => {
      const hours = calendar.days.find((day) => day.weekday === weekday);
      return {
        weekday,
        works: hours !== undefined,
        start: hours?.start_time ?? null,
        end: hours?.end_time ?? null,
      };
    }),
    branches: calendar.branches.map((branch) => ({
      id: branch.id,
      label: name(branch.name_en, branch.name_ar),
      description: branch.code,
    })),
  };
}

export function toWorkCalendarBody(values: WorkCalendarValues): WorkCalendarCreate {
  return {
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    timezone: orNull(values.timezone),
    // The schema has checked the hours of the days that are worked.
    days: values.days
      .filter((day) => day.works)
      .map(({ weekday, start, end }) => ({
        weekday,
        start_time: start ?? '',
        end_time: end ?? '',
      })),
    branch_ids: values.branches.map(({ id }) => id),
  };
}

export const EMPTY_HOLIDAY: HolidayValues = {
  name_en: '',
  name_ar: '',
  starts_on: null,
  ends_on: null,
  is_half_day: false,
};

export function toHolidayValues(holiday: HolidayRead): HolidayValues {
  return {
    name_en: holiday.name_en ?? '',
    name_ar: holiday.name_ar ?? '',
    starts_on: holiday.starts_on,
    ends_on: holiday.ends_on === holiday.starts_on ? null : holiday.ends_on,
    is_half_day: holiday.is_half_day,
  };
}

export function toHolidayBody(values: HolidayValues): HolidayCreate & { ends_on: string } {
  // The schema has checked that there is a first day.
  const start = values.starts_on ?? '';
  return {
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    starts_on: start,
    ends_on: values.ends_on ?? start,
    is_half_day: values.is_half_day,
  };
}
