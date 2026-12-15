import { render } from '@testing-library/react-native';
import type { ReactElement } from 'react';

import { type Branding, type Script, ThemeProvider, type ThemePreference } from '@/theme';

interface ThemeOptions {
  preference?: ThemePreference;
  script?: Script;
  branding?: Branding | null;
}

/** Renders `ui` inside the theme, light by default, as the app's providers would. */
export function renderWithTheme(ui: ReactElement, options: ThemeOptions = {}) {
  const { preference = 'light', script, branding } = options;
  return render(
    <ThemeProvider preference={preference} script={script} branding={branding}>
      {ui}
    </ThemeProvider>,
  );
}
