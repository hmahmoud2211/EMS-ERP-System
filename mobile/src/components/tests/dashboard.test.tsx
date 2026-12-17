import { fireEvent, screen, within } from '@testing-library/react-native';
import * as ReactNative from 'react-native';

import { BentoCell, BentoGrid, DashboardRow, DashboardWidget, StatCard } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

afterEach(() => jest.restoreAllMocks());

function windowOf(width: number) {
  jest
    .spyOn(ReactNative.Dimensions, 'get')
    .mockReturnValue({ width, height: 1000, scale: 2, fontScale: 1 });
}

const cards = ['One', 'Two', 'Three', 'Four'].map((title, index) => (
  // The third one is wide.
  <BentoCell key={title} wide={index === 2}>
    <DashboardWidget title={title} />
  </BentoCell>
));

describe('BentoGrid', () => {
  it.each([
    [390, [['One', 'Two'], ['Three'], ['Four']]],
    [700, [['One', 'Two', 'Three'], ['Four']]],
  ])('fills rows of cards of two sizes in a %i-point window', async (width, rows) => {
    windowOf(width);
    const hidden = false as boolean;
    await renderWithProviders(
      <BentoGrid testID="grid">
        {cards}
        {hidden && (
          <BentoCell>
            <DashboardWidget title="Hidden" />
          </BentoCell>
        )}
      </BentoGrid>,
    );

    const grid = screen.getByTestId('grid');
    const titles = grid.children.map((row) =>
      within(row as ReactNative.View & typeof grid)
        .queryAllByRole('header')
        .map((header) => within(header).getByText(/./).props.children as string),
    );
    expect(titles).toEqual(rows);
    expect(screen.queryByText('Hidden')).not.toBeOnTheScreen();
  });
});

describe('DashboardWidget', () => {
  it('opens its screen from the heading', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <DashboardWidget title="Security" icon="shield-account-outline" onPress={onPress}>
        <ReactNative.Text>Content</ReactNative.Text>
      </DashboardWidget>,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Security' }));
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(screen.getByText('Content')).toBeOnTheScreen();
  });

  it('shows the failure and Retry in place of its content', async () => {
    const onRetry = jest.fn();
    const error = new Error('failed');
    await renderWithProviders(
      <DashboardWidget title="Organization" error={error} onRetry={onRetry}>
        <ReactNative.Text>Content</ReactNative.Text>
      </DashboardWidget>,
    );
    expect(screen.getByText('Something went wrong. Try again.')).toBeOnTheScreen();
    expect(screen.queryByText('Content')).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('shows a skeleton while it loads', async () => {
    await renderWithProviders(
      <DashboardWidget title="Organization" loading>
        <ReactNative.Text>Content</ReactNative.Text>
      </DashboardWidget>,
    );
    expect(screen.getByRole('progressbar', { name: 'Loading' })).toBeOnTheScreen();
    expect(screen.queryByText('Content')).not.toBeOnTheScreen();
  });
});

describe('a widget behind one request', () => {
  type Query = NonNullable<React.ComponentProps<typeof DashboardWidget>['query']>;
  const widget = (query: Partial<Query>) => (
    <DashboardWidget
      title="My leave"
      query={{
        data: undefined,
        fetchStatus: 'fetching',
        error: null,
        refetch: jest.fn(),
        ...query,
      }}
    >
      <ReactNative.Text>Content</ReactNative.Text>
    </DashboardWidget>
  );

  it('waits for the answer, then shows its content', async () => {
    await renderWithProviders(widget({}));
    expect(screen.getByRole('progressbar', { name: 'Loading' })).toBeOnTheScreen();
    expect(screen.queryByText('Content')).not.toBeOnTheScreen();
    await screen.unmount();
    await renderWithProviders(widget({ data: {}, fetchStatus: 'idle' }));
    expect(screen.getByText('Content')).toBeOnTheScreen();
  });

  it('keeps what was loaded, whatever becomes of the next request', async () => {
    const failed = { data: {}, fetchStatus: 'idle', error: new Error('failed') } as const;
    await renderWithProviders(widget(failed));
    expect(screen.getByText('Content')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeOnTheScreen();
  });

  it('says that it loads once there is a network again', async () => {
    await renderWithProviders(widget({ fetchStatus: 'paused' }));
    expect(screen.getByText('This loads when you are back online.')).toBeOnTheScreen();
    expect(screen.queryByRole('progressbar')).not.toBeOnTheScreen();
    expect(screen.queryByText('Content')).not.toBeOnTheScreen();
  });

  it('offers to ask again once it failed', async () => {
    const refetch = jest.fn();
    await renderWithProviders(widget({ fetchStatus: 'idle', error: new Error('failed'), refetch }));
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });
});

describe('DashboardRow', () => {
  it('reads its lines together, and is a button only when it opens something', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <>
        <DashboardRow title="Opens" detail="14 Dec 2026" onPress={onPress} />
        <DashboardRow title="Only says" />
      </>,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Opens, 14 Dec 2026' }));
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(screen.getByText('Only says')).toBeOnTheScreen();
    expect(screen.getAllByRole('button')).toHaveLength(1);
  });
});

describe('StatCard', () => {
  it('reads the figure and its label together', async () => {
    await renderWithProviders(<StatCard label="Active users" value="1,204" />);
    expect(screen.getByLabelText('Active users: 1,204')).toBeOnTheScreen();
  });
});
