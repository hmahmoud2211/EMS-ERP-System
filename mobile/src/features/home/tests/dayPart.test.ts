import { dayPart } from '../utils/dayPart';

it.each([
  ['04:59', 'evening'],
  ['05:00', 'morning'],
  ['12:00', 'afternoon'],
  ['17:00', 'evening'],
])('greets at %s for the %s', (time, part) => {
  expect(dayPart(time)).toBe(part);
});
