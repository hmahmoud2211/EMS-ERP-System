import { fireEvent, screen, within } from '@testing-library/react-native';
import * as ReactNative from 'react-native';

import { DashboardGrid, DashboardWidget, StatCard } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

afterEach(() => jest.restoreAllMocks());

function windowOf(width: number) {
  jest
    .spyOn(ReactNative.Dimensions, 'get')
    .mockReturnValue({ width, height: 1000, scale: 2, fontScale: 1 });
}

const widgets = ['One', 'Two', 'Three'].map((title) => (
  <DashboardWidget key={title} title={title} />
));

describe('DashboardGrid', () => {
  it.each([
    [390, [['One'], ['Two'], ['Three']]],
    [700, [['One', 'Two'], ['Three']]],
    [1024, [['One', 'Two', 'Three']]],
  ])('puts the widgets in rows to fit a %i-point window', async (width, rows) => {
    windowOf(width);
    const hidden = false as boolean;
    await renderWithProviders(
      <DashboardGrid testID="grid">
        {widgets}
        {hidden && <DashboardWidget title="Hidden" />}
      </DashboardGrid>,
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

describe('StatCard', () => {
  it('reads the figure and its label together', async () => {
    await renderWithProviders(<StatCard label="Active users" value="1,204" />);
    expect(screen.getByLabelText('Active users: 1,204')).toBeOnTheScreen();
  });
});
