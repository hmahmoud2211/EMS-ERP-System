import type { ReactNode } from 'react';

import { usePreferencesStore } from '@/stores/preferencesStore';
import { ThemeProvider } from '@/theme';

import { SystemBars } from './SystemBars';

/**
 * The app's providers, outermost first (ARCHITECTURE §5): I18nProvider (P1-18), ThemeProvider,
 * QueryClientProvider and AuthProvider (P1-19, P1-20).
 */
export function AppProviders({ children }: { children: ReactNode }) {
  const themePreference = usePreferencesStore((state) => state.themePreference);
  return (
    <ThemeProvider preference={themePreference}>
      <SystemBars />
      {children}
    </ThemeProvider>
  );
}
