import { screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { StartupScreen } from '@/features/startup';
import { createTheme } from '@/theme';
import { renderWithTheme } from '@tests/utils/renderWithTheme';

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { name: 'Synthetic App' } },
}));

describe('StartupScreen', () => {
  it('shows the app name from the app config while it gets ready', async () => {
    await renderWithTheme(<StartupScreen />);

    expect(screen.getByRole('header')).toHaveTextContent('Synthetic App');
    expect(screen.getByLabelText('Synthetic App')).toBeOnTheScreen();
  });

  it('takes its colours from the theme', async () => {
    await renderWithTheme(<StartupScreen />, { preference: 'dark' });

    const { colors } = createTheme({ mode: 'dark', direction: 'ltr', script: 'latin' }).theme;
    const style = StyleSheet.flatten(screen.getByLabelText('Synthetic App').props.style);
    expect(style.backgroundColor).toBe(colors.background);
  });
});
