import { type ReactNode, useMemo } from 'react';

import type { Branding } from './branding';
import { createTheme } from './createTheme';
import { ThemeContext } from './ThemeContext';
import type { ThemeMode } from './types';
import { useTheme } from './useTheme';

interface ThemePreviewProps {
  children: ReactNode;
  mode: ThemeMode;
  /** The colours to try, such as ones an administrator is typing. */
  branding: Branding | null;
}

/**
 * The theme a sample is drawn in, such as a branding preview (DESIGN_SYSTEM §6): the given
 * appearance and colours, in the app's direction and script. Unlike `ThemeProvider` it logs no
 * rejected colour: the screen showing the preview says so itself.
 */
export function ThemePreview({ children, mode, branding }: ThemePreviewProps) {
  const { direction, script } = useTheme();
  const primary = branding?.primaryColor ?? null;
  const secondary = branding?.secondaryColor ?? null;
  const theme = useMemo(
    () =>
      createTheme({
        mode,
        direction,
        script,
        branding: { primaryColor: primary, secondaryColor: secondary },
      }).theme,
    [mode, direction, script, primary, secondary],
  );
  return <ThemeContext.Provider value={theme}>{children}</ThemeContext.Provider>;
}
