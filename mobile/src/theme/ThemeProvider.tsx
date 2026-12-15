import { type ReactNode, useEffect, useMemo } from 'react';
import { I18nManager, useColorScheme } from 'react-native';

import { logger } from '@/utils/logger';

import type { Branding } from './branding';
import { createTheme, resolveMode } from './createTheme';
import { ThemeContext } from './ThemeContext';
import type { Direction, Script, ThemePreference } from './types';

interface ThemeProviderProps {
  children: ReactNode;
  /** The user's choice: `light`, `dark`, or `system` (the default, following the OS). */
  preference: ThemePreference;
  /** The interface language's script; it picks the font family and line heights. */
  script?: Script;
  /** The active organization's colours, from the bootstrap. */
  branding?: Branding | null;
}

export function ThemeProvider({
  children,
  preference,
  script = 'latin',
  branding = null,
}: ThemeProviderProps) {
  const mode = resolveMode(preference, useColorScheme());
  const direction: Direction = I18nManager.isRTL ? 'rtl' : 'ltr';
  const primary = branding?.primaryColor ?? null;
  const secondary = branding?.secondaryColor ?? null;
  const { theme, rejected } = useMemo(
    () =>
      createTheme({
        mode,
        direction,
        script,
        branding: { primaryColor: primary, secondaryColor: secondary },
      }),
    [mode, direction, script, primary, secondary],
  );
  useEffect(() => {
    // Which colour fell back, never the organization or the value (DESIGN_SYSTEM §6).
    if (rejected.length > 0) logger.warn('theme.branding_rejected', { colors: rejected, mode });
  }, [rejected, mode]);
  return <ThemeContext.Provider value={theme}>{children}</ThemeContext.Provider>;
}
