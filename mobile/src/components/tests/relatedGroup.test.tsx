import { fireEvent, screen } from '@testing-library/react-native';

import type { DataListQuery } from '@/api';
import { ListItem, RelatedGroup } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

interface Item {
  id: string;
  name: string;
}

function listOf(items: Item[], more: Partial<DataListQuery<Item>> = {}): DataListQuery<Item> {
  return {
    items,
    isPending: false,
    fetchStatus: 'idle',
    isError: false,
    error: null,
    isRefetching: false,
    refetch: jest.fn(),
    hasNextPage: false,
    isFetchingNextPage: false,
    isFetchNextPageError: false,
    fetchNextPage: jest.fn(),
    ...more,
  };
}

const row = (item: Item) => <ListItem title={item.name} onPress={jest.fn()} />;

describe('RelatedGroup', () => {
  it('heads its first rows, adds one in words that say what, and asks for more', async () => {
    const add = jest.fn();
    const query = listOf([{ id: '1', name: 'Profile' }], { hasNextPage: true });
    await renderWithProviders(
      <RelatedGroup
        title="Documents"
        query={query}
        empty="None yet"
        add={{ label: 'Add a document', onPress: add }}
        renderItem={row}
      />,
    );
    expect(screen.getByRole('header', { name: 'Documents' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Profile' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Add a document' }));
    expect(add).toHaveBeenCalled();
    await fireEvent.press(screen.getByRole('button', { name: 'Show more' }));
    expect(query.fetchNextPage).toHaveBeenCalled();
  });

  it('says so without any, and offers nothing to whoever may not add', async () => {
    await renderWithProviders(
      <RelatedGroup title="Documents" query={listOf([])} empty="None yet" renderItem={row} />,
    );
    expect(screen.getByText('None yet')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add' })).toBeNull();
  });

  it('asks again after a failure', async () => {
    const failed = listOf([], { isError: true, error: new Error('offline') });
    await renderWithProviders(
      <RelatedGroup title="Documents" query={failed} empty="None yet" renderItem={row} />,
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Try again' }));
    expect(failed.refetch).toHaveBeenCalled();
  });
});
