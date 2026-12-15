import type { TFunction } from 'i18next';
import { z } from 'zod';

import { addDays } from '@/utils/zonedTime';
import { optionalText, requireOneName } from '@/validation/fields';

const LONGEST_HOLIDAY = 31;

const names = (t: TFunction) => ({ name_en: optionalText(t, 200), name_ar: optionalText(t, 200) });
const branch = z.object({ id: z.string(), label: z.string(), description: z.string().optional() });

const workingDay = z.object({
  /** ISO: Monday is 1, Sunday is 7. */
  weekday: z.number(),
  works: z.boolean(),
  start: z.string().nullable(),
  end: z.string().nullable(),
});

/** `WorkCalendarCreate` and `WorkCalendarUpdate`, with every weekday, worked or not. */
export function createWorkCalendarSchema(t: TFunction) {
  return z
    .object({
      ...names(t),
      /** Empty for the organization's. */
      timezone: optionalText(t, 64),
      days: z.array(workingDay),
      branches: z.array(branch),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine(({ days }, context) => {
      const issue = (index: number, field: string, message: string) =>
        context.addIssue({ code: 'custom', path: ['days', index, field], message });
      if (!days.some((day) => day.works)) issue(0, 'works', t('calendar.workCalendars.oneDay'));
      days.forEach(({ works, start, end }, index) => {
        if (!works) return;
        if (start === null) issue(index, 'start', t('validation.required'));
        if (end === null) issue(index, 'end', t('validation.required'));
        else if (start !== null && end <= start) issue(index, 'end', t('calendar.timeOrder'));
      });
    });
}
export type WorkCalendarValues = z.infer<ReturnType<typeof createWorkCalendarSchema>>;

/** `HolidayCreate` and `HolidayUpdate`. */
export function createHolidaySchema(t: TFunction) {
  return z
    .object({
      ...names(t),
      starts_on: z.string().nullable(),
      /** None: the same day. */
      ends_on: z.string().nullable(),
      is_half_day: z.boolean(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine(({ starts_on: start, ends_on: end, is_half_day: half }, context) => {
      const issue = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      if (start === null) return issue('starts_on', t('validation.required'));
      if (end === null || end === start) return;
      if (end < start) issue('ends_on', t('validation.dateOrder'));
      else if (end >= addDays(start, LONGEST_HOLIDAY)) {
        issue('ends_on', t('calendar.holidays.tooLong', { max: LONGEST_HOLIDAY }));
      } else if (half) issue('is_half_day', t('calendar.holidays.halfIsOneDay'));
    });
}
export type HolidayValues = z.infer<ReturnType<typeof createHolidaySchema>>;
