import type { ScheduleAssignment, ScheduleRead } from '../api/setUpApi';
import type {
  AssignmentValues,
  ScheduledRun,
  ShiftAssignmentValues,
} from '../schemas/setUpSchemas';
import {
  toAssignmentBody,
  toAssignmentValues,
  toShiftAssignmentBody,
} from '../utils/assignmentValues';
import {
  EMPTY_SCHEDULE,
  nextRun,
  runsOf,
  toScheduleBody,
  toScheduleValues,
} from '../utils/scheduleValues';
import { toSettingsBody, toSettingsValues } from '../utils/settingsValues';

const english = (en: string | null, ar: string | null) => en ?? ar ?? '';
const shift = (id: string) => ({ id, code: id, name_en: `${id} (synthetic)`, name_ar: null });
const day = (number: number, id = 'DAY', mode = 'office') => ({
  day: number,
  shift: shift(id),
  work_mode: mode,
});
const schedule = (overrides: object) =>
  ({
    id: 'w-1',
    code: 'OFFICE',
    name_en: 'Office week',
    name_ar: null,
    cycle_days: 7,
    cycle_starts_on: null,
    timezone: null,
    follows_holidays: true,
    days: [],
    ...overrides,
  }) as unknown as ScheduleRead;

const WEEK = schedule({ days: [1, 2, 3, 4, 7].map((number) => day(number)) });
const ROTA = schedule({
  code: 'ROTA',
  cycle_days: 8,
  cycle_starts_on: '2026-12-01',
  timezone: 'Asia/Riyadh',
  follows_holidays: false,
  days: [day(1), day(2), day(3, 'NIGHT'), day(4, 'NIGHT'), day(5, 'NIGHT', 'site')],
});
const run = (length: string, works = true): ScheduledRun => ({
  length,
  works,
  shift_id: works ? 'DAY' : null,
  shift_name: '',
  work_mode: 'office',
});

describe('a work schedule', () => {
  it('reads a week day by day', () => {
    const values = toScheduleValues(WEEK, english);
    expect(values.kind).toBe('weekly');
    const worked = values.week.filter(({ works }) => works).map(({ weekday }) => weekday);
    expect([...worked].sort()).toEqual([1, 2, 3, 4, 7]);
    expect(values.week.find(({ weekday }) => weekday === 1)).toMatchObject({
      shift_id: 'DAY',
      shift_name: 'DAY (synthetic)',
    });
    expect(values.week.find(({ weekday }) => weekday === 5)).toMatchObject({ shift_id: null });
  });

  it('reads a cycle as runs of days alike', () => {
    expect(
      runsOf(ROTA, english).map(({ length, shift_id, work_mode }) => [length, shift_id, work_mode]),
    ).toEqual([
      ['2', 'DAY', 'office'],
      ['2', 'NIGHT', 'office'],
      ['1', 'NIGHT', 'site'],
      ['3', null, 'office'],
    ]);
  });

  it.each([
    ['a week', WEEK],
    ['a cycle', ROTA],
  ])('sends %s back as it was', (_what, read) => {
    const body = toScheduleBody(toScheduleValues(read, english));
    // The app's week begins on Sunday.
    expect({ ...body, days: body.days.toSorted((a, b) => a.day - b.day) }).toEqual({
      code: read.code,
      name_en: 'Office week',
      name_ar: null,
      cycle_days: read.cycle_days,
      cycle_starts_on: read.cycle_starts_on,
      timezone: read.timezone,
      follows_holidays: read.follows_holidays,
      days: read.days.map(({ day: number, shift: { id }, work_mode: mode }) => ({
        day: number,
        shift_id: id,
        work_mode: mode,
      })),
    });
  });

  it('leaves a cycle’s first day out of a week', () => {
    const values = { ...toScheduleValues(WEEK, english), cycle_starts_on: '2026-12-01' };
    expect(toScheduleBody(values).cycle_starts_on).toBeNull();
  });

  it('numbers the days of a cycle over its days off', () => {
    const values = {
      ...EMPTY_SCHEDULE,
      kind: 'cycle' as const,
      runs: [run('1'), run('2', false), run('2')],
    };
    const body = toScheduleBody(values);
    expect(body.cycle_days).toBe(5);
    expect(body.days.map(({ day: number }) => number)).toEqual([1, 4, 5]);
  });

  it('adds days off after worked ones, and worked ones after days off', () => {
    expect(nextRun(run('3')).works).toBe(false);
    expect(nextRun(run('3', false)).works).toBe(true);
    expect(EMPTY_SCHEDULE.runs).toMatchObject([{ works: true, length: '1' }]);
    expect(EMPTY_SCHEDULE.week.some(({ works }) => works)).toBe(false);
  });
});

describe('who works a schedule', () => {
  const assignment = {
    work_schedule: { id: 'w-1' },
    starts_on: '2026-12-01',
    ends_on: null,
    cycle_offset: 0,
    business_location: { id: 'l-1' },
  } as unknown as ScheduleAssignment;

  it('shows no offset where there is none', () => {
    expect(toAssignmentValues(assignment)).toMatchObject({
      work_schedule_id: 'w-1',
      cycle_offset: '',
      business_location_id: 'l-1',
    });
    const moved = { ...assignment, cycle_offset: 3, business_location: null };
    expect(toAssignmentValues(moved)).toMatchObject({
      cycle_offset: '3',
      business_location_id: null,
    });
  });

  it('is sent for each of the employees', () => {
    const values: AssignmentValues = {
      ...toAssignmentValues(assignment),
      employees: [
        { id: 'e-1', label: 'One' },
        { id: 'e-2', label: 'Two' },
      ] as never,
    };
    expect(toAssignmentBody(values)).toEqual({
      employee_ids: ['e-1', 'e-2'],
      work_schedule_id: 'w-1',
      starts_on: '2026-12-01',
      ends_on: null,
      cycle_offset: 0,
      business_location_id: 'l-1',
    });
  });

  it('gives other days a shift, or takes them off', () => {
    const values = {
      kind: 'shift',
      employees: [{ id: 'e-1', label: 'One' }],
      shift_id: 'NIGHT',
      work_mode: 'site',
      starts_on: '2026-12-20',
      ends_on: null,
      business_location_id: 'l-1',
    } as unknown as ShiftAssignmentValues;
    const sent = {
      employee_ids: ['e-1'],
      shift_id: 'NIGHT',
      work_mode: 'site',
      starts_on: '2026-12-20',
      ends_on: '2026-12-20',
      business_location_id: 'l-1',
    };
    expect(toShiftAssignmentBody(values)).toEqual(sent);
    expect(
      toShiftAssignmentBody({ ...values, ends_on: '2026-12-22', work_mode: 'remote' }),
    ).toEqual({
      ...sent,
      work_mode: 'remote',
      ends_on: '2026-12-22',
      business_location_id: null,
    });
    expect(toShiftAssignmentBody({ ...values, kind: 'off' })).toEqual({
      ...sent,
      shift_id: null,
      work_mode: null,
      business_location_id: null,
    });
  });
});

describe('the settings', () => {
  const settings = {
    late_grace_minutes: 10,
    early_leave_grace_minutes: 5,
    absences_from: '2026-12-01',
    correction_days: 30,
    offline_hours: 72,
    location_required: false,
  } as Parameters<typeof toSettingsValues>[0];

  it('come back as they were', () => {
    expect(toSettingsBody(toSettingsValues(settings))).toEqual(settings);
  });

  it('records absences only when switched on', () => {
    expect(toSettingsValues({ ...settings, absences_from: null }).records_absences).toBe(false);
    const off = { ...toSettingsValues(settings), records_absences: false };
    expect(toSettingsBody(off).absences_from).toBeNull();
  });
});
