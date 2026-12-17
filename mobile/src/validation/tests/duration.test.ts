import { z } from 'zod';

import { createI18n } from '@/localization/i18n';
import {
  durationField,
  durationFields,
  durationMinutes,
  requireDuration,
  toDuration,
} from '@/validation/duration';

const { t } = createI18n('en');
const schema = z.object(durationFields(t)).superRefine(requireDuration(t));
const errorsOf = (hours: string, minutes: string) =>
  (schema.safeParse({ hours, minutes }).error?.issues ?? []).map(({ path, message }) => [
    path.join('.'),
    message,
  ]);

describe('a length of time', () => {
  it.each([
    ['7', '30', 450],
    ['', '45', 45],
    ['8', '', 480],
    ['24', '0', 1440],
  ])('is typed as hours and minutes: %s:%s', (hours, minutes, total) => {
    expect(errorsOf(hours, minutes)).toEqual([]);
    expect(durationMinutes({ hours, minutes })).toBe(total);
  });

  it('is typed back as it was', () => {
    expect(toDuration(450)).toEqual({ hours: '7', minutes: '30' });
    expect(toDuration(45)).toEqual({ hours: '0', minutes: '45' });
    expect(toDuration(1440)).toEqual({ hours: '24', minutes: '0' });
  });

  it('is more than nothing, and at most a day', () => {
    expect(errorsOf('', '')).toEqual([['hours', 'Enter how long.']]);
    expect(errorsOf('0', '0')).toEqual([['hours', 'Enter how long.']]);
    expect(errorsOf('24', '1')).toEqual([['hours', 'A day has 24 hours at most.']]);
  });

  it('has fewer than sixty minutes beside its hours', () => {
    expect(errorsOf('1', '59')).toEqual([]);
    expect(errorsOf('1', '60').map(([field]) => field)).toEqual(['minutes']);
    expect(errorsOf('25', '').map(([field]) => field)).toContain('hours');
  });

  it('has the API’s error about its minutes on the hours', () => {
    expect(durationField('minutes')).toBe('hours');
    expect(durationField('note')).toBe('note');
  });
});
