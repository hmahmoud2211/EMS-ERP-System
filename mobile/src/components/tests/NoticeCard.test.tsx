import { fireEvent, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { NoticeCard } from '@/components';
import { darkTokens } from '@/theme/tokens/dark';
import { lightTokens } from '@/theme/tokens/light';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('NoticeCard', () => {
  it('heads the notice, says what to know, and offers its one action', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <NoticeCard
        title="Set up two-step verification"
        message="Your role requires it."
        action={{ label: 'Set up', onPress }}
      />,
    );

    expect(screen.getByRole('header', { name: 'Set up two-step verification' })).toBeOnTheScreen();
    expect(screen.getByText('Your role requires it.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Set up' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('has no button without an action', async () => {
    await renderWithProviders(<NoticeCard title="Heads up" message="Nothing to do." />);
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
  });

  it.each([
    ['info', 'light', lightTokens.status.info],
    ['warning', 'light', lightTokens.status.warning],
    ['warning', 'dark', darkTokens.status.warning],
  ] as const)('takes the %s tone in %s mode', async (tone, preference, colors) => {
    await renderWithProviders(<NoticeCard title="Notice" message="Text." tone={tone} />, {
      preference,
    });
    const card = screen.getByRole('header', { name: 'Notice' }).parent!.parent!;
    expect(StyleSheet.flatten(card.props.style)).toMatchObject({
      backgroundColor: colors.bg,
      borderColor: colors.border,
    });
  });
});
