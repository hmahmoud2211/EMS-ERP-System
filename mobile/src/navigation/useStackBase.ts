import { useMemo } from 'react';

import { useTheme } from '@/theme';

/**
 * What every native stack's screens share: the theme's background, so no frame flashes white, and
 * a status bar that contrasts with the theme. In development and release builds iOS lets each
 * screen set the status bar, and a screen's default follows the device's appearance rather than
 * the app's theme, so `SystemBars` alone leaves dark text on a dark theme (P1-26).
 */
export function useStackBase() {
  const { mode, colors } = useTheme();
  return useMemo(
    () => ({
      contentStyle: { backgroundColor: colors.background },
      statusBarStyle: mode === 'dark' ? ('light' as const) : ('dark' as const),
    }),
    [mode, colors.background],
  );
}
