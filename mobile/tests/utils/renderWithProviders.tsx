import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react-native';
import type { ReactElement } from 'react';

import { I18nProvider, type Language, scriptOf } from '@/localization';
import { type Branding, ThemeProvider, type ThemePreference } from '@/theme';

export interface ProviderOptions {
  language?: Language;
  preference?: ThemePreference;
  branding?: Branding | null;
  queryClient?: QueryClient;
}

/** A query client for one test: no retries, and no garbage-collection timers left running. */
export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: Infinity },
      mutations: { retry: false, gcTime: Infinity },
    },
  });
}

/** Renders `ui` inside the app's providers: English, light, and a fresh query client by default. */
export function renderWithProviders(ui: ReactElement, options: ProviderOptions = {}) {
  const { language = 'en', preference = 'light', branding } = options;
  const queryClient = options.queryClient ?? createTestQueryClient();
  return render(
    <I18nProvider language={language}>
      <ThemeProvider preference={preference} script={scriptOf(language)} branding={branding}>
        <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
      </ThemeProvider>
    </I18nProvider>,
  );
}
