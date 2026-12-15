import { QueryClientProvider } from '@tanstack/react-query';
import { type ReactNode, useEffect, useMemo } from 'react';

import { queryClient, useAppFocus } from '@/api';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { applyDirection, I18nProvider, scriptOf, useLanguage } from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { type Branding, ThemeProvider } from '@/theme';

import { AuthProvider } from './AuthProvider';
import { SystemBars } from './SystemBars';

/**
 * The app's providers, outermost first (ARCHITECTURE §5): QueryClientProvider, I18nProvider,
 * ThemeProvider (with the organization's branding from the bootstrap), then AuthProvider.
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
  const themePreference = usePreferencesStore((state) => state.themePreference);
  const branding = useBranding();
  useAppFocus();
  useEffect(() => {
    // Keeps the native direction flags on the language's, for the next start (D-008).
    applyDirection(language);
  }, [language]);
  return (
    <I18nProvider language={language}>
      <ThemeProvider preference={themePreference} script={scriptOf(language)} branding={branding}>
        <SystemBars />
        <AuthProvider>{children}</AuthProvider>
      </ThemeProvider>
    </I18nProvider>
  );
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
