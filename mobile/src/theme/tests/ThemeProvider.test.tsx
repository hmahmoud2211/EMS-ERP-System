import { act, render, screen } from '@testing-library/react-native';
import { Text } from 'react-native';
import * as ReactNative from 'react-native';

import {
  breakpointFor,
  createStyles,
  resolveMode,
  ThemePreview,
  ThemeProvider,
  useTheme,
} from '@/theme';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

function Probe() {
  const theme = useTheme();
  return <Text testID="probe">{`${theme.mode} ${theme.direction} ${theme.colors.primary}`}</Text>;
}

const useStyles = createStyles((theme) => ({ text: { color: theme.colors.textPrimary } }));

function Styled() {
  return <Text testID="styled" style={useStyles().text} />;
}

describe('ThemeProvider', () => {
  it('resolves the mode from the preference, or the system under `system`', () => {
    expect(resolveMode('dark', 'light')).toBe('dark');
    expect(resolveMode('light', 'dark')).toBe('light');
    expect(resolveMode('system', 'dark')).toBe('dark');
    expect(resolveMode('system', 'light')).toBe('light');
    expect(resolveMode('system', null)).toBe('light');
  });

  it('follows the system colour scheme under `system`', async () => {
    jest.spyOn(ReactNative, 'useColorScheme').mockReturnValue('dark');
    await renderWithProviders(<Probe />, { preference: 'system' });
    expect(screen.getByTestId('probe')).toHaveTextContent(/^dark ltr/);
  });

  it('lays out right to left when the app runs in RTL', async () => {
    jest.replaceProperty(ReactNative.I18nManager, 'isRTL', true);
    await renderWithProviders(<Probe />, { language: 'ar' });
    expect(screen.getByTestId('probe')).toHaveTextContent(/^light rtl/);
  });

  it('applies the organization brand and logs a rejected one without its value', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    await renderWithProviders(<Probe />, {
      branding: { primaryColor: '#7A1F5C', secondaryColor: '#F5F5F5' },
    });

    expect(screen.getByTestId('probe')).toHaveTextContent('light ltr #7A1F5C');
    expect(warn).toHaveBeenCalledWith('theme.branding_rejected', {
      colors: ['secondary'],
      mode: 'light',
    });
    expect(JSON.stringify(warn.mock.calls)).not.toContain('#F5F5F5');
  });

  it('draws a preview in the given mode and colours, without logging a rejection', async () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => undefined);
    await renderWithProviders(
      <ThemePreview mode="dark" branding={{ primaryColor: '#FFEB3B', secondaryColor: '#000000' }}>
        <Probe />
      </ThemePreview>,
    );

    expect(screen.getByTestId('probe')).toHaveTextContent('dark ltr #FFEB3B');
    expect(warn).not.toHaveBeenCalled();
  });

  it('re-renders styles from createStyles when the mode changes', async () => {
    const view = await render(
      <ThemeProvider preference="light">
        <Styled />
      </ThemeProvider>,
    );
    const lightColor = screen.getByTestId('styled').props.style.color;

    await act(async () => {
      await view.rerender(
        <ThemeProvider preference="dark">
          <Styled />
        </ThemeProvider>,
      );
    });

    expect(screen.getByTestId('styled').props.style.color).not.toBe(lightColor);
  });

  it('refuses to be used outside the provider', async () => {
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
    await expect(render(<Probe />)).rejects.toThrow('useTheme must be used inside ThemeProvider');
  });
});

describe('breakpointFor', () => {
  const breakpoints = { tablet: 600, largeTablet: 900 };

  it.each([
    [320, 'phone'],
    [599, 'phone'],
    [600, 'tablet'],
    [899, 'tablet'],
    [900, 'largeTablet'],
  ])('puts a window %i wide in %s', (width, expected) => {
    expect(breakpointFor(width, breakpoints)).toBe(expected);
  });
});

afterEach(() => jest.restoreAllMocks());
