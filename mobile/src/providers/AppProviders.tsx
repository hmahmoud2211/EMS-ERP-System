import { QueryClientProvider } from '@tanstack/react-query';
import { type ReactNode, useEffect, useMemo } from 'react';

import { queryClient, useAppFocus, useNetworkStatus } from '@/api';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { applyDirection, I18nProvider, scriptOf, useLanguage } from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { type Branding, type ThemePreference, ThemeProvider } from '@/theme';

import { ToastProvider } from '@/components';

import { AuthProvider } from './AuthProvider';
import { StepUpProvider } from './StepUpProvider';
import { SystemBars } from './SystemBars';

/**
 * The app's providers, outermost first (ARCHITECTURE §5): QueryClientProvider, I18nProvider,
 * ThemeProvider (with the organization's branding from the bootstrap), ToastProvider,
 * StepUpProvider, then AuthProvider. They also report the device's network to TanStack Query
 * (`useNetworkStatus`). While someone is signed in, their account's time zone and theme apply
 * (D-083).
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemedProviders>{children}</ThemedProviders>
    </QueryClientProvider>
  );
}

function ThemedProviders({ children }: { children: ReactNode }) {
  const language = useLanguage();
  const deviceTheme = usePreferencesStore((state) => state.themePreference);
  const account = useBootstrapQuery().data?.user;
  const themePreference = asThemePreference(account?.theme_preference) ?? deviceTheme;
  const branding = useBranding();
  useAppFocus();
  useNetworkStatus();
  useEffect(() => {
    // Keeps the native direction flags on the language's, for the next start (D-008).
    applyDirection(language);
  }, [language]);
  return (
    <I18nProvider language={language} timeZone={account?.timezone}>
      <ThemeProvider preference={themePreference} script={scriptOf(language)} branding={branding}>
        <SystemBars />
        <ToastProvider>
          <StepUpProvider>
            <AuthProvider>{children}</AuthProvider>
          </StepUpProvider>
        </ToastProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}

const THEME_PREFERENCES: readonly string[] = [
  'light',
  'dark',
  'system',
] satisfies ThemePreference[];

/** The account's theme, read as text from the bootstrap: a value this app doesn't know is ignored. */
function asThemePreference(value: string | null | undefined): ThemePreference | null {
  return value && THEME_PREFERENCES.includes(value) ? (value as ThemePreference) : null;
}

/** The active organization's colours; the theme checks their contrast before using them. */
function useBranding(): Branding | null {
  const branding = useBootstrapQuery().data?.branding;
  const primaryColor = branding?.primary_color ?? null;
  const secondaryColor = branding?.secondary_color ?? null;
  return useMemo(
    () => (primaryColor || secondaryColor ? { primaryColor, secondaryColor } : null),
    [primaryColor, secondaryColor],
  );
}
