import { useMemo } from 'react';
import { type Control, useFieldArray, useFormState, useWatch } from 'react-hook-form';

import { useFormatters, useTimeZone } from '@/localization';

import type { AttendanceDay } from '../api/attendanceApi';
import { type CorrectionValues, MAX_STAYS } from '../schemas/requestSchemas';
import { emptyStay } from '../utils/requestValues';
import { stayDates } from '../utils/stayDates';

/** The check-ins and check-outs of a correction as they are filled in, each with the date it
 * falls on where that isn't the day itself. */
export function useStayList(
  control: Control<CorrectionValues>,
  day: Pick<AttendanceDay, 'date' | 'work'>,
) {
  const format = useFormatters();
  const timeZone = useTimeZone();
  const { fields, append, remove } = useFieldArray({ control, name: 'stays' });
  const stays = useWatch({ control, name: 'stays' });
  const { errors } = useFormState({ control, name: 'stays' });
  const dates = useMemo(
    () => stayDates(stays, day.date, day.work, timeZone),
    [stays, day, timeZone],
  );
  const other = (date: string | undefined, time: string | null | undefined) =>
    date && time && date !== day.date ? format.calendarDate(date) : undefined;
  return {
    rows: fields.map((field, index) => ({
      key: field.id,
      index,
      remote: stays[index]?.work_mode === 'remote',
      placeName: stays[index]?.business_location_name ?? '',
      /** Formatted, and only where it is another date than the day's. */
      dates: {
        check_in: other(dates[index]?.check_in, stays[index]?.check_in),
        check_out: other(dates[index]?.check_out, stays[index]?.check_out),
      },
      remove: () => remove(index),
    })),
    add:
      fields.length < MAX_STAYS
        ? () => append(emptyStay(stays.at(-1)?.work_mode), { shouldFocus: false })
        : null,
    error: errors.stays?.root?.message ?? errors.stays?.message,
  };
}
