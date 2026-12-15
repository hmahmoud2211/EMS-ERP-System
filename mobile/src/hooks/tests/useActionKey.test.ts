import { renderHook } from '@testing-library/react-native';

import { IDEMPOTENCY_HEADER } from '@/api';

import { useActionKey } from '../useActionKey';

describe('useActionKey', () => {
  it('keeps the key while the same thing is sent again, and changes it otherwise', async () => {
    const { result } = await renderHook(() => useActionKey());
    const key = (body: unknown) => result.current.headersFor(body)[IDEMPOTENCY_HEADER];
    const first = key({ id: 'a', version: 1 });
    expect(first).toBeTruthy();
    expect(key({ id: 'a', version: 1 })).toBe(first);
    const second = key({ id: 'a', version: 2 });
    expect(second).not.toBe(first);

    // The action worked: the same thing again is a new action.
    result.current.done();
    expect(key({ id: 'a', version: 2 })).not.toBe(second);
  });
});
