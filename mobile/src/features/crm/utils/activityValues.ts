import { instantOf, wallTimeOf } from '@/utils/zonedTime';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { ActivityRead } from '../api/crmApi';
import type { ActivityValues } from '../schemas/activitySchema';
import { inChargeOf } from './customerValues';

export const EMPTY_ACTIVITY: ActivityValues = {
  kind: 'call',
  subject: '',
  customer_id: null,
  has_record: false,
  contact_id: '',
  date: null,
  time: null,
  done: false,
  reminder: '',
  owner_user_id: null,
  notes: '',
  result: '',
};

/** An activity in the form's fields, its time on the user's clock. */
export function toActivityValues(activity: ActivityRead, timeZone: string): ActivityValues {
  const { date, time } = wallTimeOf(activity.scheduled_at, timeZone);
  const minutes = activity.remind_minutes_before;
  return {
    kind: activity.kind,
    subject: activity.subject,
    customer_id: activity.customer?.id ?? null,
    // What it is about stays.
    has_record: true,
    contact_id: activity.contact?.id ?? '',
    date,
    time,
    done: activity.status === 'done',
    reminder: minutes === null ? '' : String(minutes),
    owner_user_id: activity.owner?.id ?? null,
    notes: activity.notes ?? '',
    result: activity.result ?? '',
  };
}

/** Whether it took place: a note is about what is known already. */
export const isPast = ({ kind, done }: Pick<ActivityValues, 'kind' | 'done'>) =>
  done || kind === 'note';

/** The form has checked that the day and the time are there. */
export function toActivityBody(values: ActivityValues, timeZone: string) {
  const past = isPast(values);
  const wall = { date: values.date ?? '', time: values.time ?? '' };
  return {
    customer_id: values.customer_id,
    done: past,
    fields: {
      kind: values.kind,
      subject: values.subject,
      scheduled_at: instantOf(wall, timeZone),
      contact_id: orNull(values.contact_id),
      notes: orNull(values.notes),
      // Nothing came yet of what is still ahead, and nobody is reminded of what is over.
      ...(past ? { result: orNull(values.result) } : {}),
      remind_minutes_before: past ? null : toWholeNumber(values.reminder),
      ...inChargeOf(values),
    },
  };
}
export type ActivityBody = ReturnType<typeof toActivityBody>;
