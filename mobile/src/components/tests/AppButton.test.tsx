import { fireEvent, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { AppButton } from '@/components';
import { createTheme } from '@/theme';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('AppButton', () => {
  it('is a labelled button that answers a press', async () => {
    const onPress = jest.fn();
    await renderWithProviders(<AppButton label="Save" onPress={onPress} />);

    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['disabled', { disabled: true }, { disabled: true, busy: false }],
    ['loading', { loading: true }, { disabled: true, busy: true }],
  ])('ignores presses while %s, and says so', async (_state, props, a11y) => {
    const onPress = jest.fn();
    await renderWithProviders(<AppButton label="Save" onPress={onPress} {...props} />);

    const button = screen.getByRole('button', { name: 'Save' });
    await fireEvent.press(button);
    expect(onPress).not.toHaveBeenCalled();
    expect(button.props.accessibilityState).toEqual(a11y);
  });

  it('keeps the 44-point target and the theme’s colours in dark mode', async () => {
    await renderWithProviders(<AppButton label="Save" onPress={jest.fn()} />, {
      preference: 'dark',
    });

    const { colors, layout } = createTheme({
      mode: 'dark',
      direction: 'ltr',
      script: 'latin',
    }).theme;
    const style = StyleSheet.flatten(screen.getByRole('button').props.style);
    expect(style.minHeight).toBeGreaterThanOrEqual(layout.minTouchTarget);
    expect(style.backgroundColor).toBe(colors.primary);
    expect(StyleSheet.flatten(screen.getByText('Save').props.style).color).toBe(colors.onPrimary);
  });

  it('uses the danger colour for a destructive action', async () => {
    await renderWithProviders(
      <AppButton label="Sign out" onPress={jest.fn()} variant="destructive" icon="logout" />,
    );

    const { status } = createTheme({ mode: 'light', direction: 'ltr', script: 'latin' }).theme;
    expect(StyleSheet.flatten(screen.getByText('Sign out').props.style).color).toBe(
      status.danger.fg,
    );
  });
});
