import { knownIcon } from '../icons';

it('takes an icon from the API only when the app has it', () => {
  expect(knownIcon('bullhorn-outline', 'alert-outline')).toBe('bullhorn-outline');
  expect(knownIcon('not-an-icon', 'alert-outline')).toBe('alert-outline');
  expect(knownIcon(null, 'alert-outline')).toBe('alert-outline');
});
