import { addMonths, monthOf, monthWindow, weekdayOf, WEEKDAYS, weeksOf } from '../month';

describe('a month', () => {
  it('is whole weeks from Sunday, with its neighbours’ days', () => {
    const weeks = weeksOf('2026-12-01');
    expect(WEEKDAYS).toEqual([7, 1, 2, 3, 4, 5, 6]);
    expect(weeks).toHaveLength(5);
    expect(weeks[0]).toEqual([
      '2026-11-29',
      '2026-11-30',
      '2026-12-01',
      '2026-12-02',
      '2026-12-03',
      '2026-12-04',
      '2026-12-05',
    ]);
    expect(weeks.at(-1)?.at(-1)).toBe('2027-01-02');
  });

  it('fits in four weeks, or takes six', () => {
    // February 2026 starts on a Sunday; May 2027 starts on a Saturday.
    expect(weeksOf('2026-02-01')).toHaveLength(4);
    expect(weeksOf('2027-05-01')).toHaveLength(6);
  });

  it('counts months over a year’s end', () => {
    expect(monthOf('2026-12-31')).toBe('2026-12-01');
    expect(addMonths('2026-12-01', 1)).toBe('2027-01-01');
    expect(addMonths('2026-01-01', -1)).toBe('2025-12-01');
    expect([weekdayOf('2026-12-13'), weekdayOf('2026-12-14')]).toEqual([7, 1]);
  });
});

describe('a month’s days', () => {
  it('run from its first to its last', () => {
    expect(monthWindow('2026-12-01')).toEqual({ first: '2026-12-01', last: '2026-12-31' });
    expect(monthWindow('2028-02-01').last).toBe('2028-02-29');
  });
});
