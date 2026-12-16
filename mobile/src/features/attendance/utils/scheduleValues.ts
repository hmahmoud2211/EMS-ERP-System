import { WEEKDAYS } from '@/utils/month';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { ScheduledDay, ScheduleRead } from '../api/setUpApi';
import type { ScheduledRun, ScheduleValues } from '../schemas/setUpSchemas';

const DAYS_IN_WEEK = 7;
type Name = (english: string | null, arabic: string | null) => string;
type Scheduled = Omit<ScheduledRun, 'length'>;

const OFF: Scheduled = { works: false, shift_id: null, shift_name: '', work_mode: 'office' };

/** Another run of days: worked after days off, and off after worked ones. */
export function nextRun(before: ScheduledRun | undefined): ScheduledRun {
  return { ...OFF, works: !before?.works, length: '1' };
}

/** A new schedule: no day is worked until it is switched on. */
export const EMPTY_SCHEDULE: ScheduleValues = {
  code: '',
  name_en: '',
  name_ar: '',
  kind: 'weekly',
  week: WEEKDAYS.map((weekday) => ({ ...OFF, weekday })),
  runs: [nextRun(undefined)],
  cycle_starts_on: null,
  timezone: '',
  follows_holidays: true,
};

type Shape = Pick<ScheduleRead, 'cycle_days' | 'cycle_starts_on' | 'days'>;

/** Its days are weekdays, rather than days counted from a date. */
export const isWeekly = (schedule: Pick<ScheduleRead, 'cycle_starts_on'>) =>
  schedule.cycle_starts_on === null;

/** A schedule's days as runs that are alike, days off included, in their order. */
export function runsOf(schedule: Shape, name: Name): ScheduledRun[] {
  const byDay = new Map(schedule.days.map((day) => [day.day, day]));
  const runs: ScheduledRun[] = [];
  for (let day = 1; day <= schedule.cycle_days; day += 1) {
    const scheduled = toScheduled(byDay.get(day), name);
    const last = runs.at(-1);
    const alike =
      last && last.shift_id === scheduled.shift_id && last.work_mode === scheduled.work_mode;
    if (alike) last.length = String(Number(last.length) + 1);
    else runs.push({ ...scheduled, length: '1' });
  }
  return runs;
}

function toScheduled(day: ScheduleRead['days'][number] | undefined, name: Name): Scheduled {
  if (!day) return OFF;
  const { shift, work_mode: mode } = day;
  return {
    works: true,
    shift_id: shift.id,
    shift_name: name(shift.name_en, shift.name_ar),
    work_mode: mode,
  };
}

export function toScheduleValues(schedule: ScheduleRead, name: Name): ScheduleValues {
  const weekly = isWeekly(schedule);
  return {
    code: schedule.code,
    name_en: schedule.name_en ?? '',
    name_ar: schedule.name_ar ?? '',
    kind: weekly ? 'weekly' : 'cycle',
    week: weekly
      ? WEEKDAYS.map((weekday) => ({
          ...toScheduled(
            schedule.days.find(({ day }) => day === weekday),
            name,
          ),
          weekday,
        }))
      : EMPTY_SCHEDULE.week,
    runs: weekly ? EMPTY_SCHEDULE.runs : runsOf(schedule, name),
    cycle_starts_on: schedule.cycle_starts_on,
    timezone: schedule.timezone ?? '',
    follows_holidays: schedule.follows_holidays,
  };
}

const worked = (day: number, { shift_id: shift, work_mode: mode }: Scheduled): ScheduledDay => ({
  day,
  // The schema has checked that a worked day has one.
  shift_id: shift ?? '',
  work_mode: mode,
});

/** The API takes the days that are worked, by number: of the week, or of the cycle. */
export function toScheduleBody(values: ScheduleValues) {
  const cycle = values.kind === 'cycle';
  const days: ScheduledDay[] = [];
  let length = DAYS_IN_WEEK;
  if (cycle) {
    length = 0;
    for (const run of values.runs) {
      const last = length + (toWholeNumber(run.length) ?? 0);
      for (let day = length + 1; run.works && day <= last; day += 1) days.push(worked(day, run));
      length = last;
    }
  } else {
    for (const day of values.week) if (day.works) days.push(worked(day.weekday, day));
  }
  return {
    code: values.code,
    name_en: orNull(values.name_en),
    name_ar: orNull(values.name_ar),
    cycle_days: length,
    cycle_starts_on: cycle ? values.cycle_starts_on : null,
    timezone: orNull(values.timezone),
    follows_holidays: values.follows_holidays,
    days,
  };
}
