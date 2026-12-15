import { StatusBar } from 'expo-status-bar';
import * as SystemUI from 'expo-system-ui';
import { useEffect } from 'react';

import { useTheme } from '@/theme';

/** The status bar and the root view's background follow the theme. */
export function SystemBars() {
  const { mode, colors } = useTheme();
  useEffect(() => {
    void SystemUI.setBackgroundColorAsync(colors.background);
  }, [colors.background]);
  return <StatusBar style={mode === 'dark' ? 'light' : 'dark'} />;
}
