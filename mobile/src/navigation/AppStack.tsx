import { isRunningInExpoGo } from 'expo';
import { Stack } from 'expo-router';
import { useMemo } from 'react';
import { Platform } from 'react-native';

import { useTheme } from '@/theme';

// Expo Go's own Info.plist leaves the status bar to the app, where a screen that sets it is an
// error; `SystemBars` draws it there.
const screensSetStatusBar = () => !(Platform.OS === 'ios' && isRunningInExpoGo());

/**
 * Every native stack of the app: at the root, before sign-in, and behind it. Its screens have the
 * theme's background, so no frame flashes white, and draw their own header (`ScreenContainer`),
 * while the platform's back gesture stays. In development and release builds iOS lets each screen
 * set the status bar, and a screen's default follows the device's appearance rather than the app's
 * theme, so `SystemBars` alone leaves dark text on a dark theme (P1-26).
 */
export function AppStack() {
  const { mode, colors } = useTheme();
  const options = useMemo(
    () => ({
      headerShown: false,
      contentStyle: { backgroundColor: colors.background },
      ...(screensSetStatusBar() && {
        statusBarStyle: mode === 'dark' ? ('light' as const) : ('dark' as const),
      }),
    }),
    [mode, colors.background],
  );
  return <Stack screenOptions={options} />;
}
