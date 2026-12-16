import { instantOf, wallTimeOf } from '@/utils/zonedTime';

import type { AttendanceDay, Stay } from '../api/attendanceApi';
import type { CorrectedStay, OvertimeRead } from '../api/requestsApi';
import type { OvertimeValues, StayValues } from '../schemas/requestSchemas';
import { stayDates } from './stayDates';

type Name = (english: string | null, arabic: string | null) => string;
type TimedStay = Pick<Stay, 'check_in_at' | 'check_out_at' | 'work_mode' | 'business_location'>;

/** Check-ins and check-outs in the form's fields, on the user's clock. */
export function toStayValues(
  stays: readonly TimedStay[],
  timeZone: string,
  name: Name,
): StayValues[] {
  return stays.map((stay) => {
    const place = stay.business_location;
    return {
      check_in: wallTimeOf(stay.check_in_at, timeZone).time,
      check_out: stay.check_out_at && wallTimeOf(stay.check_out_at, timeZone).time,
      work_mode: stay.work_mode,
      business_location_id: place?.id ?? null,
      business_location_name: place ? name(place.name_en, place.name_ar) : '',
    };
  });
}

/** What a correction starts from: what the day has, or else one check-in to fill in. Its times
 * are never taken from the plan: a correction says when somebody was really there. */
export function firstStays(day: AttendanceDay, timeZone: string, name: Name): StayValues[] {
  const recorded = day.attendance?.stays ?? [];
  return recorded.length > 0
    ? toStayValues(recorded, timeZone, name)
    : [emptyStay(day.work?.work_mode)];
}

export function emptyStay(mode: StayValues['work_mode'] = 'office'): StayValues {
  return {
    check_in: null,
    check_out: null,
    work_mode: mode,
    business_location_id: null,
    business_location_name: '',
  };
}

/** The form's clock times as the API's instants, each on the date that follows from the others. */
export function toCorrectedStays(
  stays: readonly StayValues[],
  day: Pick<AttendanceDay, 'date' | 'work'>,
  timeZone: string,
): CorrectedStay[] {
  const dates = stayDates(stays, day.date, day.work, timeZone);
  return stays.map((stay, index) => {
    // The schema has checked the times.
    const at = (field: 'check_in' | 'check_out') =>
      instantOf({ date: dates[index]?.[field] ?? day.date, time: stay[field] ?? '' }, timeZone);
    return {
      check_in_at: at('check_in'),
      check_out_at: at('check_out'),
      work_mode: stay.work_mode,
      business_location_id: stay.work_mode === 'remote' ? null : stay.business_location_id,
    };
  });
}

export function toOvertimeValues(request: OvertimeRead): OvertimeValues {
  const minutes = request.minutes % 60;
  return {
    work_date: request.work_date,
    hours: String((request.minutes - minutes) / 60),
    minutes: String(minutes),
    reason: request.reason,
    request_type_id: null,
  };
}
