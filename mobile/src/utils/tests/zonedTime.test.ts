import { addDays, instantOf, wallTimeOf } from '../zonedTime';

describe('time in the user’s own time zone', () => {
  it('turns an instant into what a clock there shows, and back', () => {
    const wall = { date: '2026-12-16', time: '00:30' };
    expect(wallTimeOf('2026-12-15T22:30:00Z', 'Africa/Cairo')).toEqual(wall);
    expect(instantOf(wall, 'Africa/Cairo')).toBe('2026-12-15T22:30:00.000Z');
  });

  it('follows the change of the clocks on either side', () => {
    // Berlin goes from UTC+1 to UTC+2 on 29 March 2026 at 02:00, and back on 25 October at 03:00.
    const zone = 'Europe/Berlin';
    expect(instantOf({ date: '2026-03-29', time: '01:59' }, zone)).toBe('2026-03-29T00:59:00.000Z');
    expect(instantOf({ date: '2026-03-29', time: '03:00' }, zone)).toBe('2026-03-29T01:00:00.000Z');
    expect(instantOf({ date: '2026-10-25', time: '04:00' }, zone)).toBe('2026-10-25T03:00:00.000Z');
  });

  it('shows midnight as 00:00 of the new day', () => {
    expect(wallTimeOf('2026-12-15T00:00:00Z', 'UTC')).toEqual({
      date: '2026-12-15',
      time: '00:00',
    });
  });

  it('counts days over the end of a month and a year', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01');
    expect(addDays('2028-03-01', -1)).toBe('2028-02-29');
  });
});
