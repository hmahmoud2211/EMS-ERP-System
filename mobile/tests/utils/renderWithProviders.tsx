import { render } from '@testing-library/react-native';
import type { ReactElement } from 'react';

import { I18nProvider, type Language, scriptOf } from '@/localization';
import { type Branding, ThemeProvider, type ThemePreference } from '@/theme';

export interface ProviderOptions {
  language?: Language;
  preference?: ThemePreference;
  branding?: Branding | null;
}

/** Renders `ui` inside the app's language and theme providers: English and light by default. */
export function renderWithProviders(ui: ReactElement, options: ProviderOptions = {}) {
  const { language = 'en', preference = 'light', branding } = options;
  return render(
    <I18nProvider language={language}>
      <ThemeProvider preference={preference} script={scriptOf(language)} branding={branding}>
        {ui}
      </ThemeProvider>
    </I18nProvider>,
  );
}
