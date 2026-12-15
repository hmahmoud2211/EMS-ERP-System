import { listRequest } from '@/api';

describe('listRequest', () => {
  it('asks for one page, with the search and filters, and can be cancelled', () => {
    const signal = new AbortController().signal;
    expect(listRequest('', { signal })).toEqual({
      params: { limit: 30, cursor: undefined, q: undefined },
      signal,
    });
    expect(listRequest('ali', { cursor: 'c-2', signal }, { status: 'active' }).params).toEqual({
      limit: 30,
      cursor: 'c-2',
      q: 'ali',
      status: 'active',
    });
  });
});
