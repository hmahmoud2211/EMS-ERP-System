import { fireEvent, screen } from '@testing-library/react-native';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

import { HubSections, PeriodSwitcher } from '@/components';

describe('PeriodSwitcher', () => {
  const labels = { previousLabel: 'Previous month', nextLabel: 'Next month' };

  it('moves to the period before and after', async () => {
    const [back, on] = [jest.fn(), jest.fn()];
    await renderWithProviders(
      <PeriodSwitcher {...labels} title="December 2026" onPrevious={back} onNext={on} />,
    );
    expect(screen.getByRole('header', { name: 'December 2026' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Previous month' }));
    expect([back.mock.calls.length, on.mock.calls.length]).toEqual([1, 0]);
    await fireEvent.press(screen.getByRole('button', { name: 'Next month' }));
    expect(on).toHaveBeenCalledTimes(1);
  });

  it('ends at the last period there is', async () => {
    await renderWithProviders(
      <PeriodSwitcher {...labels} title="December 2026" onPrevious={jest.fn()} />,
    );
    expect(screen.getByRole('button', { name: 'Next month' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Previous month' })).toBeEnabled();
  });
});

describe('HubSections', () => {
  it('puts the sections under their headings, in the order they come', async () => {
    const open = jest.fn();
    const section = (key: string, group?: string) => ({
      key,
      title: `Section ${key}`,
      group,
      icon: 'clock-outline' as const,
      onPress: () => open(key),
    });
    await renderWithProviders(
      <HubSections sections={[section('a', 'Mine'), section('b', 'Team'), section('c', 'Mine')]} />,
    );
    const titles = screen
      .getAllByText(/^(Mine|Team|Section .)$/)
      .map((each) => each.props.children);
    expect(titles).toEqual(['Mine', 'Section a', 'Section c', 'Team', 'Section b']);
    await fireEvent.press(screen.getByRole('button', { name: 'Section b' }));
    expect(open).toHaveBeenCalledWith('b');
  });
});
