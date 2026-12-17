import type { SyncEntry } from '@/offline';

import {
  ME,
  now,
  plannedDay,
  recordedDay,
  syntheticStay,
  TODAY,
  YESTERDAY,
} from './attendanceFixtures';
import { checkState, forgotToCheckOut } from '../utils/checkState';
import { ALL_FIGURES, dayFigures, dayStatus, isOver } from '../utils/dayStatus';
import { emptyStay, firstStays, toCorrectedStays, toOvertimeValues } from '../utils/requestValues';
import { stayDates } from '../utils/stayDates';
import { arrivedLate } from '../utils/stays';
import { countTeam } from '../utils/teamParts';
import { workdayProgress } from '../utils/workday';

const CAIRO = 'Africa/Cairo';
const english = (en: string | null, ar: string | null) => en ?? ar ?? '';
// From ten in the evening to six, on the 15th.
const NIGHT = { starts_at: '2026-12-15T20:00:00Z', ends_at: '2026-12-16T04:00:00Z' };
// From half past midnight to eight, on the 15th.
const EARLY = { starts_at: '2026-12-14T22:30:00Z', ends_at: '2026-12-15T06:00:00Z' };

describe('the dates of a day’s times', () => {
  const dates = (planned: typeof NIGHT | null, ...times: (string | null)[][]) =>
    stayDates(
      times.map(([start = null, end = null]) => ({ check_in: start, check_out: end })),
      YESTERDAY,
      planned,
      CAIRO,
    ).map(({ check_in: start, check_out: end }) => [start.slice(8), end.slice(8)]);

  it.each([
    ['a day’s work', null, [['08:00', '16:00']], [['15', '15']]],
    ['past midnight', null, [['18:00', '01:00']], [['15', '16']]],
    ['the same time again is a day later', null, [['08:00', '08:00']], [['15', '16']]],
    [
      'a second check-in after midnight',
      null,
      [
        ['20:00', '23:00'],
        ['00:30', '04:00'],
      ],
      [
        ['15', '15'],
        ['16', '16'],
      ],
    ],
    ['a night shift they came early to', NIGHT, [['21:40', '06:05']], [['15', '16']]],
    ['a night shift they came to after midnight', NIGHT, [['00:30', '06:00']], [['16', '16']]],
    ['a shift after midnight, come to before it', EARLY, [['23:50', '08:00']], [['14', '15']]],
    ['a time the plan knows nothing of', EARLY, [['12:00', '13:00']], [['15', '15']]],
    ['nothing entered yet', NIGHT, [[null, null]], [['15', '15']]],
    [
      'a gap keeps the date so far',
      null,
      [
        ['22:00', '01:00'],
        [null, '03:00'],
      ],
      [
        ['15', '16'],
        ['16', '16'],
      ],
    ],
  ])('%s', (_what, planned, times, expected) => {
    expect(dates(planned, ...times)).toEqual(expected);
  });
});

describe('a correction', () => {
  const day = recordedDay(YESTERDAY, {
    stays: [
      syntheticStay('2026-12-15T06:20:00Z', '2026-12-15T10:00:00Z', {
        business_location: { id: 'l-1', name_en: 'Head office (synthetic)', name_ar: null },
      } as object),
      syntheticStay('2026-12-15T11:00:00Z', null, { work_mode: 'remote' }),
    ],
  });

  it('starts from what the day has, on the user’s clock', () => {
    expect(firstStays(day, CAIRO, english)).toEqual([
      {
        check_in: '08:20',
        check_out: '12:00',
        work_mode: 'office',
        business_location_id: 'l-1',
        business_location_name: 'Head office (synthetic)',
      },
      { ...emptyStay('remote'), check_in: '13:00' },
    ]);
  });

  it('takes the place from the plan, but never a time', () => {
    const planned = plannedDay(YESTERDAY);
    const onSite = { ...planned, work: planned.work && { ...planned.work, work_mode: 'site' } };
    expect(firstStays(onSite as typeof planned, CAIRO, english)).toEqual([emptyStay('site')]);
    expect(firstStays({ ...planned, work: null }, CAIRO, english)).toEqual([emptyStay()]);
  });

  it('is sent as moments, and remote work at no place', () => {
    const stays = [
      { ...emptyStay(), check_in: '22:00', check_out: '01:30', business_location_id: 'l-1' },
      {
        ...emptyStay('remote'),
        check_in: '02:00',
        check_out: '03:00',
        business_location_id: 'l-1',
      },
    ];
    expect(toCorrectedStays(stays, { date: YESTERDAY, work: null }, CAIRO)).toEqual([
      {
        check_in_at: '2026-12-15T20:00:00.000Z',
        check_out_at: '2026-12-15T23:30:00.000Z',
        work_mode: 'office',
        business_location_id: 'l-1',
      },
      {
        check_in_at: '2026-12-16T00:00:00.000Z',
        check_out_at: '2026-12-16T01:00:00.000Z',
        work_mode: 'remote',
        business_location_id: null,
      },
    ]);
  });
});

it('shows overtime in hours and minutes', () => {
  const request = { work_date: TODAY, minutes: 135, reason: 'Synthetic' };
  expect(toOvertimeValues(request as Parameters<typeof toOvertimeValues>[0])).toEqual({
    work_date: TODAY,
    hours: '2',
    minutes: '15',
    reason: 'Synthetic',
    request_type_id: null,
  });
});

describe('a day', () => {
  it('stands where the API says, or else where its plan leaves it', () => {
    expect(dayStatus(recordedDay(YESTERDAY, { status: 'absent' }), TODAY)).toBe('absent');
    expect(dayStatus(plannedDay(YESTERDAY), TODAY)).toBe('unrecorded');
    expect(dayStatus(plannedDay(TODAY), TODAY)).toBe('planned');
    const free = { ...plannedDay(TODAY), work: null };
    expect(dayStatus({ ...free, kind: 'holiday' }, TODAY)).toBe('holiday');
    expect(dayStatus({ ...free, kind: 'day_off' }, TODAY)).toBe('day_off');
    expect(dayStatus({ ...free, kind: null }, TODAY)).toBe('unplanned');
    // A whole day of leave leaves nothing to work; half a day leaves the rest of the plan.
    expect(dayStatus({ ...free, time_off: 'full' }, YESTERDAY)).toBe('on_leave');
    expect(dayStatus(plannedDay(TODAY, { time_off: 'morning' }), TODAY)).toBe('planned');
  });

  it('names only the figures there are', () => {
    const day = recordedDay(TODAY, { worked_minutes: 480, overtime_minutes: 30 });
    expect(dayFigures(day, ALL_FIGURES)).toEqual([
      { figure: 'worked', minutes: 480 },
      { figure: 'overtime', minutes: 30 },
    ]);
    expect(dayFigures(day, ['late', 'overtime'])).toEqual([{ figure: 'overtime', minutes: 30 }]);
    expect(dayFigures(plannedDay(TODAY), ALL_FIGURES)).toEqual([]);
  });

  it('is over once it is closed, or past with nothing recorded', () => {
    expect(isOver(recordedDay(YESTERDAY, { is_closed: false }), TODAY)).toBe(false);
    expect(isOver(recordedDay(TODAY, { is_closed: true }), TODAY)).toBe(true);
    expect(isOver(plannedDay(YESTERDAY), TODAY)).toBe(true);
    expect(isOver(plannedDay(TODAY), TODAY)).toBe(false);
  });
});

it('tells a check-in that waited on the phone from one on a slow network', () => {
  expect(arrivedLate('2026-12-16T06:00:00Z', '2026-12-16T06:05:00Z')).toBe(false);
  expect(arrivedLate('2026-12-16T06:00:00Z', '2026-12-16T06:05:01Z')).toBe(true);
  expect(arrivedLate('2026-12-16T06:00:00Z', null)).toBe(false);
});

describe('where somebody stands', () => {
  const waiting = (path: string, body: object = {}) =>
    ({ path, body, madeAt: Date.parse('2026-12-16T09:30:00Z') }) as SyncEntry;
  const IN = waiting('/me/attendance/actions/check-in', {
    occurred_at: '2026-12-16T09:00:00Z',
    work_mode: 'site',
  });
  const OUT = waiting('/me/attendance/actions/check-out');
  const open = now({ open_stay: syntheticStay('2026-12-16T06:00:00Z', null), can_check_in: false });

  it('is what the API says', () => {
    expect(checkState(open, [])).toEqual({
      checkedIn: { at: '2026-12-16T06:00:00Z', mode: 'office' },
      checkedOutAt: null,
      kept: false,
      canCheckIn: false,
      canCheckOut: true,
    });
    expect(checkState(now(), [])).toMatchObject({ canCheckIn: true, canCheckOut: false });
  });

  it('is either way when nothing is known', () => {
    expect(checkState(undefined, [])).toMatchObject({ canCheckIn: true, canCheckOut: true });
  });

  it('follows the last thing this device hasn’t sent', () => {
    expect(checkState(now(), [IN])).toEqual({
      checkedIn: { at: '2026-12-16T09:00:00Z', mode: 'site' },
      checkedOutAt: null,
      kept: true,
      canCheckIn: false,
      canCheckOut: true,
    });
    expect(checkState(open, [IN, OUT])).toEqual({
      checkedIn: null,
      checkedOutAt: '2026-12-16T09:30:00.000Z',
      kept: true,
      canCheckIn: true,
      canCheckOut: false,
    });
  });

  it('is forgotten only on a day before', () => {
    expect(forgotToCheckOut(open, TODAY)).toBe(false);
    expect(forgotToCheckOut({ ...open, day: plannedDay(YESTERDAY) }, TODAY)).toBe(true);
    expect(forgotToCheckOut(now({ day: plannedDay(YESTERDAY) }), TODAY)).toBe(false);
    expect(forgotToCheckOut(undefined, TODAY)).toBe(false);
  });
});

describe('how much of today is over', () => {
  // Planned from eight to four in Cairo, and it is eleven.
  const AT = Date.parse(`${TODAY}T09:00:00Z`);
  const ELEVEN = `${TODAY}T09:00:00Z`;
  const morning = syntheticStay(`${TODAY}T06:00:00Z`, `${TODAY}T07:30:00Z`);
  const back = syntheticStay(`${TODAY}T08:00:00Z`, null);
  const today = recordedDay(TODAY, { status: 'open', stays: [morning, back] });
  const progress = (...args: [ReturnType<typeof now>, SyncEntry[]?]) =>
    workdayProgress(args[0], checkState(args[0], args[1] ?? []), TODAY, AT);

  it('adds up the stays, the open one until now', () => {
    expect(progress(now({ day: today, open_stay: back }))).toEqual({ minutes: 150, planned: 480 });
  });

  it('ends with a check-out that is only on this device', () => {
    const out = {
      path: '/me/attendance/actions/check-out',
      body: { occurred_at: `${TODAY}T08:30:00Z` },
      madeAt: Date.parse(ELEVEN),
    } as unknown as SyncEntry;
    expect(progress(now({ day: today, open_stay: back }), [out])?.minutes).toBe(120);
  });

  it('says nothing before they check in, of a day without planned hours, or of another day', () => {
    expect(progress(now({ day: plannedDay(TODAY) }))).toBeNull();
    expect(progress(now({ day: plannedDay(TODAY, { work: null }) }))).toBeNull();
    expect(progress(now({ day: plannedDay(YESTERDAY), open_stay: back }))).toBeNull();
    expect(progress(now({ day: null }))).toBeNull();
  });
});

it('puts everybody in one part of the team', () => {
  const at = (day: Parameters<typeof dayStatus>[0]) => ({ employee: ME, day });
  const people = [
    at(plannedDay(TODAY)),
    at(plannedDay(TODAY, { time_off: 'full' })),
    at(plannedDay(TODAY, { kind: 'holiday', work: null })),
    at(recordedDay(TODAY, { status: 'open' })),
    at(recordedDay(TODAY, { status: 'present' })),
    at(recordedDay(TODAY, { status: 'absent' })),
  ];
  expect(countTeam(people, TODAY)).toEqual({
    working: 1,
    done: 1,
    expected: 1,
    absent: 1,
    leave: 1,
    free: 1,
  });
});
