import { ApiError } from '@/api';

import { renameApiFields, withRenamedFields } from '../renameApiFields';

const detail = (field: string, message = 'Wrong.') => ({
  field,
  code: 'out_of_range',
  message,
  params: {},
});
const refused = new ApiError({
  kind: 'response',
  code: 'validation_error',
  status: 422,
  requestId: 'req-1',
  details: [detail('steps.2.sla_hours'), detail('name_en', 'Too long.')],
});
const rename = (field: string) => field.replace(/^steps\.\d+\./, '');

describe('the API’s field errors in a form', () => {
  it('take the form’s names, and stay the same error otherwise', () => {
    const renamed = renameApiFields(refused, rename) as ApiError;
    expect(renamed).toBeInstanceOf(ApiError);
    expect(renamed).toMatchObject({ code: 'validation_error', status: 422, requestId: 'req-1' });
    expect(renamed.details).toEqual([detail('sla_hours'), detail('name_en', 'Too long.')]);
  });

  it('may be explained in other words, by the form’s name', () => {
    const renamed = renameApiFields(refused, rename, ({ field, message }) =>
      field === 'sla_hours' ? 'At least an hour.' : message,
    ) as ApiError;
    expect(renamed.details.map(({ message }) => message)).toEqual([
      'At least an hour.',
      'Too long.',
    ]);
  });

  it('leave any other failure alone', async () => {
    const other = new Error('Synthetic');
    expect(renameApiFields(other, rename)).toBe(other);
    await expect(withRenamedFields(Promise.reject(other), rename)).rejects.toBe(other);
  });

  it('are renamed as a request fails, and an answer passes through', async () => {
    await expect(withRenamedFields(Promise.resolve('saved'), rename)).resolves.toBe('saved');
    await expect(withRenamedFields(Promise.reject(refused), rename)).rejects.toMatchObject({
      details: [{ field: 'sla_hours' }, { field: 'name_en' }],
    });
  });
});
