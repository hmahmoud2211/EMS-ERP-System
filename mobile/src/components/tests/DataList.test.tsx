import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, renderHook, screen, waitFor } from '@testing-library/react-native';

import { ApiError, type ListResponse, type PageRequest, useInfiniteListQuery } from '@/api';
import { DataList, type DataListProps, ListItem } from '@/components';
import { glyphOf } from '@tests/utils/icons';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';

interface Row {
  id: string;
  name: string;
}

type Query = DataListProps<Row>['query'];

// A list query in a given state, for the states the list shows.
function queryIn(state: Partial<Query>): Query {
  return {
    items: [],
    isPending: false,
    fetchStatus: 'idle',
    isError: false,
    error: null,
    refetch: jest.fn(),
    isRefetching: false,
    hasNextPage: false,
    isFetchingNextPage: false,
    isFetchNextPageError: false,
    fetchNextPage: jest.fn(),
    ...state,
  } as Query;
}

const ROWS: Row[] = [
  { id: '1', name: 'Row one (synthetic)' },
  { id: '2', name: 'Row two (synthetic)' },
];

function renderList(query: Query, props: Partial<DataListProps<Row>> = {}) {
  return renderWithProviders(
    <DataList
      testID="list"
      query={query}
      keyExtractor={(row) => row.id}
      renderItem={(row) => <ListItem title={row.name} />}
      {...props}
    />,
  );
}

// Scrolls to the end of content `height` tall, where the list asks for the next page. The list
// checks its end only once it knows its content's size, and once for each size.
async function scrollToEnd(height = 500) {
  const list = screen.getByTestId('list');
  await fireEvent(list, 'contentSizeChange', 100, height);
  await fireEvent.scroll(list, {
    nativeEvent: {
      contentOffset: { y: height },
      contentSize: { height, width: 100 },
      layoutMeasurement: { height: 100, width: 100 },
    },
  });
}

describe('DataList rows', () => {
  const hidden = { includeHiddenElements: true };

  it('have the icon of their list, unless a row has its own, or is a person', async () => {
    await renderList(queryIn({ items: ROWS }), {
      empty: { icon: 'domain' },
      renderItem: (row) => <ListItem title={row.name} person={row.id === '2'} />,
    });
    expect(screen.getAllByText(glyphOf('domain'), hidden)).toHaveLength(1);
    expect(screen.getByText('RT', hidden)).toBeTruthy();
  });

  it.each([
    ['in all', { items: ROWS, total: 1250 }, false, 'Total: 1,250'],
    ['as a search’s results', { items: ROWS, total: 2 }, true, 'Found: 2'],
  ])('are counted where the API counts them, %s', async (_, state, filtered, count) => {
    await renderList(queryIn(state), { filtered });
    expect(screen.getByText(count)).toBeOnTheScreen();
  });

  it('are not counted when there are none, which the empty state says', async () => {
    await renderList(queryIn({ items: [], total: 0 }), { filtered: true });
    expect(screen.queryByText(/Found|Total/)).toBeNull();
    expect(screen.getByText('No results')).toBeOnTheScreen();
  });
});

describe('DataList order', () => {
  const choice = { key: 'newest', label: 'sort.newest' } as const;
  const sort = { choices: [choice], chosen: choice, choose: jest.fn() };
  const button = () => screen.queryByRole('button', { name: 'Sort by: Newest first' });

  it.each([
    ['is offered for several records', { items: ROWS }, true],
    ['stays while they load in a new one', { items: [], isPending: true }, true],
    ['is left out for one record', { items: ROWS.slice(0, 1) }, false],
    ['is left out for none', { items: [] }, false],
  ])('%s', async (_, state, offered) => {
    await renderList(queryIn(state), { sort });
    expect(button() !== null).toBe(offered);
  });

  it('opens choices without the icon of the records', async () => {
    await renderList(queryIn({ items: ROWS }), { sort, empty: { icon: 'domain' } });
    await fireEvent.press(button()!);
    expect(await screen.findByRole('button', { name: 'Newest first' })).toBeOnTheScreen();
    const icons = screen.queryAllByText(glyphOf('domain'), { includeHiddenElements: true });
    expect(icons).toHaveLength(ROWS.length);
  });
});

describe('DataList states', () => {
  it('shows a skeleton while the first page loads', async () => {
    await renderList(queryIn({ isPending: true, fetchStatus: 'fetching' }));
    expect(screen.getByRole('progressbar', { name: 'Loading' })).toBeOnTheScreen();
  });

  it('says it is offline when the first page waits for the network', async () => {
    await renderList(queryIn({ isPending: true, fetchStatus: 'paused' }));
    expect(screen.getByRole('header')).toHaveTextContent("You're offline");
    expect(screen.queryByRole('progressbar')).toBeNull();
  });

  it('shows the error with a retry', async () => {
    const refetch = jest.fn();
    const error = new ApiError({ kind: 'response', status: 500, code: 'internal_error' });
    await renderList(queryIn({ isError: true, error, refetch }));

    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it('says when there is nothing yet, with the action it is given', async () => {
    const onPress = jest.fn();
    await renderList(queryIn({}), { empty: { action: { label: 'Add user', onPress } } });

    expect(screen.getByRole('header')).toHaveTextContent('Nothing here yet');
    await fireEvent.press(screen.getByRole('button', { name: 'Add user' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('says when nothing matches the filters, and clears them', async () => {
    const onClearFilters = jest.fn();
    await renderList(queryIn({}), { filtered: true, onClearFilters });

    expect(screen.getByRole('header')).toHaveTextContent('No results');
    await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
    expect(onClearFilters).toHaveBeenCalledTimes(1);
  });

  it('keeps its header above every state', async () => {
    await renderList(queryIn({ isPending: true }), {
      header: <ListItem title="Search here" />,
    });
    expect(screen.getByText('Search here')).toBeOnTheScreen();
  });
});

describe('DataList pages', () => {
  it('asks for the next page at the end, once', async () => {
    const fetchNextPage = jest.fn();
    await renderList(queryIn({ items: ROWS, hasNextPage: true, fetchNextPage }));

    expect(fetchNextPage).not.toHaveBeenCalled();
    await scrollToEnd();
    expect(fetchNextPage).toHaveBeenCalledTimes(1);
  });

  it('waits while a page loads, and shows that it does', async () => {
    const fetchNextPage = jest.fn();
    await renderList(
      queryIn({ items: ROWS, hasNextPage: true, isFetchingNextPage: true, fetchNextPage }),
    );

    await scrollToEnd();
    expect(fetchNextPage).not.toHaveBeenCalled();
    expect(screen.getByLabelText('Loading')).toBeOnTheScreen();
  });

  it('offers a retry when the next page failed, instead of asking again on its own', async () => {
    const fetchNextPage = jest.fn();
    await renderList(
      queryIn({ items: ROWS, hasNextPage: true, isFetchNextPageError: true, fetchNextPage }),
    );

    await scrollToEnd();
    expect(fetchNextPage).not.toHaveBeenCalled();
    expect(screen.getByText("Couldn't load more.")).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(fetchNextPage).toHaveBeenCalledTimes(1);
  });

  it('stops at the last page', async () => {
    const fetchNextPage = jest.fn();
    await renderList(queryIn({ items: ROWS, hasNextPage: false, fetchNextPage }));

    await scrollToEnd();
    expect(fetchNextPage).not.toHaveBeenCalled();
  });
});

function page(rows: Row[], nextCursor: string | null): ListResponse<Row> {
  return {
    items: rows,
    page: { limit: 1, has_more: nextCursor !== null, next_cursor: nextCursor },
  };
}

describe('useInfiniteListQuery', () => {
  it('follows the cursor, joins the pages, and stops at the last', async () => {
    const fetchPage = jest.fn(({ cursor }: PageRequest) =>
      Promise.resolve(cursor === 'c2' ? page([ROWS[1]!], null) : page([ROWS[0]!], 'c2')),
    );
    const queryClient = createTestQueryClient();
    const { result } = await renderHook(
      () => useInfiniteListQuery({ queryKey: ['rows'], fetchPage }),
      {
        wrapper: ({ children }) => (
          <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
        ),
      },
    );

    await waitFor(() => expect(result.current.items).toEqual([ROWS[0]]));
    expect(fetchPage).toHaveBeenLastCalledWith({
      cursor: undefined,
      signal: expect.any(AbortSignal),
    });
    expect(result.current.hasNextPage).toBe(true);

    await act(() => result.current.fetchNextPage());
    await waitFor(() => expect(result.current.items).toEqual(ROWS));
    expect(fetchPage).toHaveBeenLastCalledWith({ cursor: 'c2', signal: expect.any(AbortSignal) });
    expect(result.current.hasNextPage).toBe(false);
  });

  it('trusts has_more over a cursor the last page still carries', async () => {
    const fetchPage = jest.fn(() =>
      Promise.resolve({ items: ROWS, page: { limit: 2, has_more: false, next_cursor: 'c9' } }),
    );
    const queryClient = createTestQueryClient();
    const { result } = await renderHook(
      () => useInfiniteListQuery({ queryKey: ['rows'], fetchPage }),
      {
        wrapper: ({ children }) => (
          <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
        ),
      },
    );

    await waitFor(() => expect(result.current.items).toEqual(ROWS));
    expect(result.current.hasNextPage).toBe(false);
  });
});

describe('DataList with a search box', () => {
  it('searches, says when nothing matches, and clears the search', async () => {
    const search = {
      search: 'zz',
      setSearch: jest.fn(),
      term: 'zz',
      filtered: true,
      clear: jest.fn(),
    };
    await renderList(queryIn({}), { search, searchLabel: 'Search rows' });

    await fireEvent.changeText(screen.getByLabelText('Search rows'), 'zzz');
    expect(search.setSearch).toHaveBeenCalledWith('zzz');
    expect(screen.getByText('No results')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
    expect(search.clear).toHaveBeenCalled();
  });
});
