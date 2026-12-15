import { QueryClientProvider } from '@tanstack/react-query';
import { type ReactNode, useEffect, useState } from 'react';

import { createQueryClient, useAppFocus } from '@/api';
import { applyDirection, I18nProvider, scriptOf, useLanguage } from '@/localization';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { ThemeProvider } from '@/theme';

import { SystemBars } from './SystemBars';

/**
 * The app's providers, outermost first (ARCHITECTURE §5): I18nProvider, ThemeProvider,
 * QueryClientProvider, then AuthProvider (P1-20).
 */
export function AppProviders({ children }: { children: ReactNode }) {
  const language = useLanguage();
  const themePreference = usePreferencesStore((state) => state.themePreference);
  const [queryClient] = useState(createQueryClient);
  useAppFocus();
  useEffect(() => {
    // Keeps the native direction flags on the language's, for the next start (D-008).
    applyDirection(language);
  }, [language]);
  return (
    <I18nProvider language={language}>
      <ThemeProvider preference={themePreference} script={scriptOf(language)}>
        <QueryClientProvider client={queryClient}>
          <SystemBars />
          {children}
        </QueryClientProvider>
      </ThemeProvider>
    </I18nProvider>
  );
}
