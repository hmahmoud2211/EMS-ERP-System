import { fireEvent, screen } from '@testing-library/react-native';
import { Text } from 'react-native';

import {
  ActivityItem,
  BarChart,
  KPICard,
  type KPICardProps,
  SegmentedBar,
  TrendText,
} from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('BarChart', () => {
  const bars = [
    { key: 'sun', label: 'Sun', value: 465, detail: 'Sunday: 7 h 45 min' },
    { key: 'mon', label: 'Mon', value: null, detail: 'Monday: Day off' },
  ];

  it('gives each bar’s own figure when it is pressed, until it is pressed again', async () => {
    await renderWithProviders(<BarChart bars={bars} caption="The last 2 days" />);
    expect(screen.getByText('The last 2 days')).toBeOnTheScreen();

    const sunday = screen.getByRole('button', { name: 'Sunday: 7 h 45 min' });
    await fireEvent.press(sunday);
    expect(screen.getByText('Sunday: 7 h 45 min')).toBeOnTheScreen();
    expect(screen.getByRole('button', { selected: true })).toBe(sunday);
    expect(screen.queryByText('The last 2 days')).not.toBeOnTheScreen();

    // A day with nothing known still has its place, and says why.
    await fireEvent.press(screen.getByRole('button', { name: 'Monday: Day off' }));
    expect(screen.getByText('Monday: Day off')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Monday: Day off' }));
    expect(screen.getByText('The last 2 days')).toBeOnTheScreen();
  });
});

describe('SegmentedBar', () => {
  it('names each part with its count, and leaves out those of nothing', async () => {
    await renderWithProviders(
      <SegmentedBar
        parts={[
          { key: 'in', label: 'At work', count: 1204, tone: 'info' },
          { key: 'out', label: 'Absent', count: 0, tone: 'danger' },
        ]}
      />,
    );
    expect(screen.getByLabelText('At work: 1,204')).toBeOnTheScreen();
    expect(screen.queryByText('Absent')).not.toBeOnTheScreen();
  });
});

describe('KPICard', () => {
  const card = (props: Partial<KPICardProps>) => (
    <KPICard label="My week" icon="chart-bar" value="9 h" onPress={jest.fn()} {...props} />
  );

  it('is one button, read out with its figure and what is under it', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      card({ detail: 'This week', note: 'Draft', children: <Text>Bars</Text>, onPress }),
    );
    const button = screen.getByRole('button', { name: 'My week' });
    expect(button).toHaveAccessibilityValue({ text: '9 h, This week, Draft' });
    expect(screen.getByText('Bars')).toBeOnTheScreen();
    await fireEvent.press(button);
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('shows no figure while it loads', async () => {
    await renderWithProviders(card({ loading: true }));
    expect(screen.getByRole('progressbar', { name: 'Loading' })).toBeOnTheScreen();
    expect(screen.queryByText('9 h')).not.toBeOnTheScreen();
  });

  it('keeps Retry within reach when the request failed', async () => {
    const onRetry = jest.fn();
    await renderWithProviders(card({ error: new Error('failed'), onRetry }));
    expect(screen.queryByText('9 h')).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe('ActivityItem', () => {
  it('is read out whole, and opens its record', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <ActivityItem
        title="Approved"
        detail="REQ-1"
        when="Today, 10:15"
        icon="bell-outline"
        fresh="New"
        onPress={onPress}
      />,
    );
    await fireEvent.press(
      screen.getByRole('button', { name: 'New, Approved, REQ-1, Today, 10:15' }),
    );
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('is no button when there is nothing to open', async () => {
    await renderWithProviders(<ActivityItem title="Moved" when="Today" icon="bell-outline" last />);
    expect(screen.getByLabelText('Moved, Today')).toBeOnTheScreen();
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
  });
});

it('TrendText says how a figure compares in words, whatever the arrow', async () => {
  await renderWithProviders(<TrendText direction="down" label="1 h less than the week before" />);
  expect(screen.getByText('1 h less than the week before')).toBeOnTheScreen();
});
