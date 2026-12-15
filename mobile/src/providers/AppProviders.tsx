import { type ReactNode, useEffect } from 'react';

import { applyDirection, I18nProvider, scriptOf, useLanguage } from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { ThemeProvider } from '@/theme';

import { SystemBars } from './SystemBars';

/**
 * The app's providers, outermost first (ARCHITECTURE §5): I18nProvider, ThemeProvider, then
 * QueryClientProvider and AuthProvider (P1-19, P1-20).
 */
export function AppProviders({ children }: { children: ReactNode }) {
  const language = useLanguage();
  const themePreference = usePreferencesStore((state) => state.themePreference);
  useEffect(() => {
    // Keeps the native direction flags on the language's, for the next start (D-008).
    applyDirection(language);
  }, [language]);
  return (
    <I18nProvider language={language}>
      <ThemeProvider preference={themePreference} script={scriptOf(language)}>
        <SystemBars />
        {children}
      </ThemeProvider>
    </I18nProvider>
  );
}
