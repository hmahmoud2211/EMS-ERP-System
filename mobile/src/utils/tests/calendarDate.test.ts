import { readCalendarDate } from '../calendarDate';

describe('a calendar date from a link', () => {
  it('is taken as it is when there is such a day', () => {
    expect(readCalendarDate('2026-12-15')).toBe('2026-12-15');
    expect(readCalendarDate('2028-02-29')).toBe('2028-02-29');
  });

  it.each([
    undefined,
    '',
    'today',
    '2026-13-45',
    '2026-02-30',
    '2027-02-29',
    '26-12-15',
    '2026-12-15T10:00:00Z',
    ' 2026-12-15',
  ])('is nothing for %p', (value) => expect(readCalendarDate(value)).toBe(''));
});
