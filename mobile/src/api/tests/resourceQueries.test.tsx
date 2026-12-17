import { QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import { createTestQueryClient } from '@tests/utils/renderWithProviders';
import type { PropsWithChildren } from 'react';

import { type ListFilters, type PageRequest, resourceQueries } from '@/api';

const LIMIT = 30;

// Two pages of a list of three; only the first is asked how many there are.
function pages() {
  return jest.fn((_term: string, { cursor }: PageRequest, filters: ListFilters = {}) =>
    Promise.resolve({
      items: cursor ? [{ id: '3' }] : [{ id: '1' }, { id: '2' }],
      page: {
        limit: LIMIT,
        has_more: !cursor,
        next_cursor: cursor ? null : 'next',
        total: filters.include_total ? 3 : null,
      },
    }),
  );
}

function renderList(counted: boolean) {
  const list = pages();
  const queries = resourceQueries('things', { list, get: jest.fn() }, { counted });
  const client = createTestQueryClient();
  const wrapper = ({ children }: PropsWithChildren) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  return { list, hook: renderHook(() => queries.useList('', true, { status: 'on' }), { wrapper }) };
}

describe('a resource’s list', () => {
  it('asks how many there are once, with its first page, and keeps it', async () => {
    const { list, hook } = renderList(true);
    const { result } = await hook;
    await waitFor(() => expect(result.current.items).toHaveLength(2));
    expect(result.current.total).toBe(3);
    expect(list.mock.calls[0]?.[2]).toEqual({ status: 'on', include_total: true });

    await act(async () => void (await result.current.fetchNextPage()));
    await waitFor(() => expect(result.current.items).toHaveLength(3));
    expect(list.mock.calls[1]?.[2]).toEqual({ status: 'on' });
    expect(result.current.total).toBe(3);
  });

  it('asks for no count where the API has none', async () => {
    const { list, hook } = renderList(false);
    const { result } = await hook;
    await waitFor(() => expect(result.current.items).toHaveLength(2));
    expect(list.mock.calls[0]?.[2]).toEqual({ status: 'on' });
    expect(result.current.total).toBeNull();
  });
});
