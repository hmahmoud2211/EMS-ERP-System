import { screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { StartupScreen } from '@/features/startup';
import { createTheme } from '@/theme';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { name: 'Synthetic App' } },
}));

describe('StartupScreen', () => {
  it('shows the app name and a labelled progress indicator', async () => {
    await renderWithProviders(<StartupScreen />);

    expect(screen.getByRole('header')).toHaveTextContent('Synthetic App');
    expect(screen.getByLabelText('Loading')).toBeOnTheScreen();
  });

  it('labels the indicator in Arabic and uses the Arabic font', async () => {
    await renderWithProviders(<StartupScreen />, { language: 'ar' });

    expect(screen.getByLabelText('جارٍ التحميل')).toBeOnTheScreen();
    const title = StyleSheet.flatten(screen.getByRole('header').props.style);
    expect(title.fontFamily).toBe('IBMPlexSansArabic_600SemiBold');
  });

  it('takes its colours from the theme', async () => {
    await renderWithProviders(<StartupScreen />, { preference: 'dark' });

    const { colors } = createTheme({ mode: 'dark', direction: 'ltr', script: 'latin' }).theme;
    const title = StyleSheet.flatten(screen.getByRole('header').props.style);
    expect(title.color).toBe(colors.textPrimary);
  });
});
