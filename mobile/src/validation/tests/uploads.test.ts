import { filesAs } from '../uploads';

it('puts the API’s errors about files on the form’s own field', () => {
  const rename = filesAs('documents');
  expect(rename('file_ids')).toBe('documents');
  expect(rename('file_ids.0')).toBe('documents');
  expect(rename('reason')).toBe('reason');
});
