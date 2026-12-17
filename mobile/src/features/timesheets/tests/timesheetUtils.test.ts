import { minutesLeft, toEntry, toEntryValues, entryField } from '../utils/entryValues';
import { daysOf, toEntryBody, totalMinutes, weekFromKnown, withEntry } from '../utils/weeks';
import {
  CENTER,
  DESIGN,
  entry,
  MONDAY,
  ownWeek,
  SATURDAY,
  sheet,
  SITE,
  SUNDAY,
  TODAY,
} from './timesheetFixtures';

const english = (en: string | null, ar: string | null) => en ?? ar ?? '';

describe("a week's entries", () => {
  const first = entry({ note: 'First' });
  const second = entry({ note: 'Second', minutes: 30 });
  const monday = entry({ work_date: MONDAY, minutes: 60 });

  it('are shown by day, each with its place in the week', () => {
    const days = daysOf(SUNDAY, [first, second, monday]);
    expect(days).toHaveLength(7);
    expect(days[0]).toEqual({
      date: SUNDAY,
      minutes: 480,
      entries: [
        { entry: first, position: 1 },
        { entry: second, position: 2 },
      ],
    });
    expect(days[1]).toEqual({
      date: MONDAY,
      minutes: 60,
      entries: [{ entry: monday, position: 3 }],
    });
    expect(days[6]).toEqual({ date: SATURDAY, minutes: 0, entries: [] });
    expect(totalMinutes([first, second, monday])).toBe(540);
  });

  it('take a new one at its day, after those that are there', () => {
    const added = entry({ note: 'Third' });
    expect(withEntry([first, monday], null, added)).toEqual([first, added, monday]);
  });

  it('change where they are, or move to another day', () => {
    const longer = { ...first, minutes: 480 };
    expect(withEntry([first, second, monday], first, longer)).toEqual([longer, second, monday]);
    const moved = { ...first, work_date: MONDAY };
    expect(withEntry([first, second, monday], first, moved)).toEqual([second, moved, monday]);
  });

  it('are found again although their names were read anew, and removed', () => {
    const renamed = { ...second, activity_code: { ...second.activity_code, name_en: 'Drawing' } };
    expect(withEntry([first, renamed, monday], second, null)).toEqual([first, monday]);
  });

  it('say so when the one to change is gone', () => {
    expect(withEntry([first], second, null)).toBeNull();
    expect(withEntry([first], second, second)).toBeNull();
  });

  it('are sent by their ids', () => {
    expect(toEntryBody(first)).toEqual({
      work_date: SUNDAY,
      activity_code_id: DESIGN.id,
      cost_center_id: CENTER.id,
      minutes: 450,
      note: 'First',
    });
    expect(toEntryBody({ ...first, cost_center: null }).cost_center_id).toBeNull();
  });
});

describe('the week of a day that was never read', () => {
  const known = [ownWeek(sheet())];

  it('is the one that was read, if the day is in it', () => {
    expect(weekFromKnown(SUNDAY, known, TODAY)).toBe(known[0]);
    expect(weekFromKnown(SATURDAY, known, TODAY)).toBe(known[0]);
  });

  it.each([
    ['2026-12-12', '2026-12-06', '2026-12-12', true],
    ['2026-12-06', '2026-12-06', '2026-12-12', true],
    ['2026-12-20', '2026-12-20', '2026-12-26', false],
  ])('begins on the same weekday: %s', (day, startsOn, endsOn, canChange) => {
    expect(weekFromKnown(day, known, TODAY)).toEqual({
      starts_on: startsOn,
      ends_on: endsOn,
      version: null,
      can_change: canChange,
      timesheet: null,
    });
  });

  it('is unknown while no week was read', () => {
    expect(weekFromKnown(TODAY, [], TODAY)).toBeNull();
  });
});

describe('an entry in its form', () => {
  it('starts empty on its day', () => {
    expect(toEntryValues(null, TODAY, english)).toEqual({
      work_date: TODAY,
      activity_code_id: null,
      hours: '',
      minutes: '',
      cost_center_id: null,
      cost_center_name: '',
      note: '',
    });
  });

  it('comes back as it was', () => {
    const values = toEntryValues(entry({ note: 'Panels' }), TODAY, english);
    expect(values).toEqual({
      work_date: SUNDAY,
      activity_code_id: DESIGN.id,
      hours: '7',
      minutes: '30',
      cost_center_id: CENTER.id,
      cost_center_name: 'Engineering',
      note: 'Panels',
    });
    expect(toEntryBody(toEntry(values, DESIGN))).toEqual(toEntryBody(entry({ note: 'Panels' })));
  });

  it('has no cost center or note unless they are given', () => {
    const values = { ...toEntryValues(null, TODAY, english), hours: '2' };
    expect(toEntry(values, SITE)).toEqual({
      work_date: TODAY,
      activity_code: SITE,
      cost_center: null,
      minutes: 120,
      note: null,
    });
  });

  it('has what the rest of its day leaves', () => {
    const others = [entry(), entry({ minutes: 30 }), entry({ work_date: MONDAY, minutes: 60 })];
    expect(minutesLeft(others, SUNDAY)).toBe(960);
    expect(minutesLeft(others, TODAY)).toBe(1440);
  });

  it('shows the errors of its own fields only', () => {
    const name = entryField(1);
    expect(name('entries.1.note')).toBe('note');
    expect(name('entries.1.minutes')).toBe('hours');
    expect(name('entries.10.note')).toBe('entries.10.note');
    expect(name('entries.0.note')).toBe('entries.0.note');
  });
});
