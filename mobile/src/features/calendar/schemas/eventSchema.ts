import type { TFunction } from 'i18next';
import { z } from 'zod';

import { addDays } from '@/utils/zonedTime';
import { optionalText, requiredText } from '@/validation/fields';

const LONGEST_DAYS = 366;
const MAX_ATTENDEES = 200;

const person = z.object({ id: z.string(), label: z.string(), description: z.string().optional() });

/** `EventCreate` and `EventUpdate`, with each date and time a field of its own. */
export function createEventSchema(t: TFunction) {
  return z
    .object({
      title: requiredText(t, 200),
      event_type: z.enum(['company', 'department', 'meeting', 'deadline']),
      visibility: z.enum(['organization', 'department', 'invitees']),
      department_id: z.string().nullable(),
      all_day: z.boolean(),
      start_date: z.string().nullable(),
      start_time: z.string().nullable(),
      /** None: the day it starts on. */
      end_date: z.string().nullable(),
      end_time: z.string().nullable(),
      location: optionalText(t, 200),
      description: optionalText(t, 2000),
      /** Minutes before, or empty for no reminder. */
      reminder: z.string(),
      attendees: z
        .array(person)
        .max(MAX_ATTENDEES, t('calendar.tooManyAttendees', { max: MAX_ATTENDEES })),
    })
    .superRefine((values, context) => {
      const issue = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const required = t('validation.required');
      if (values.visibility === 'department' && values.department_id === null) {
        issue('department_id', required);
      }
      const { all_day: allDay, start_date: start, start_time: from, end_time: to } = values;
      const end = values.end_date ?? start;
      if (start === null || end === null) issue('start_date', required);
      else if (end < start) issue('end_date', t('validation.dateOrder'));
      else if (end >= addDays(start, LONGEST_DAYS)) issue('end_date', t('calendar.tooLong'));
      if (allDay) return;
      if (from === null) issue('start_time', required);
      if (to === null) issue('end_time', required);
      else if (from !== null && start === end && to <= from) {
        issue('end_time', t('calendar.timeOrder'));
      }
    });
}
export type EventValues = z.infer<ReturnType<typeof createEventSchema>>;
