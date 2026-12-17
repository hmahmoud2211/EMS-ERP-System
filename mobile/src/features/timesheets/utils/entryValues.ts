import { durationMinutes, MINUTES_IN_A_DAY, toDuration } from '@/validation/duration';
import { orNull } from '@/validation/fields';

import type { ActivitySummary } from '../api/setUpApi';
import type { TimesheetEntry } from '../api/timesheetsApi';
import type { EntryValues } from '../schemas/timesheetSchemas';
import { totalMinutes } from './weeks';

type Name = (english: string | null, arabic: string | null) => string;

/** An entry in the form's fields, or an empty one for a day. */
export function toEntryValues(
  entry: TimesheetEntry | null,
  date: string | null,
  name: Name,
): EntryValues {
  if (!entry) {
    return {
      work_date: date,
      activity_code_id: null,
      hours: '',
      minutes: '',
      cost_center_id: null,
      cost_center_name: '',
      note: '',
    };
  }
  const center = entry.cost_center;
  return {
    work_date: entry.work_date,
    activity_code_id: entry.activity_code.id,
    ...toDuration(entry.minutes),
    cost_center_id: center?.id ?? null,
    cost_center_name: center ? name(center.name_en, center.name_ar) : '',
    note: entry.note ?? '',
  };
}

/** The entry that the form says, as the API would show it: the schema has checked the fields. */
export function toEntry(values: EntryValues, activity: ActivitySummary): TimesheetEntry {
  const { cost_center_id: centerId, cost_center_name: name } = values;
  return {
    work_date: values.work_date ?? '',
    activity_code: activity,
    // The form knows its name in one language, which is shown until the API has said both.
    cost_center:
      centerId === null ? null : { id: centerId, code: '', name_en: name, name_ar: name },
    minutes: durationMinutes(values),
    note: orNull(values.note),
  };
}

/** How much of a day is left beside the other entries: it has 24 hours over all of them. */
export function minutesLeft(others: readonly TimesheetEntry[], date: string): number {
  return MINUTES_IN_A_DAY - totalMinutes(others.filter((entry) => entry.work_date === date));
}

/** The form's field for one the API names: it checks the whole week, and only this entry's errors
 * belong to the form. */
export function entryField(index: number) {
  const prefix = `entries.${index}.`;
  return (name: string): string => {
    if (!name.startsWith(prefix)) return name;
    const field = name.slice(prefix.length);
    return field === 'minutes' ? 'hours' : field;
  };
}
