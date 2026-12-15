import { Stack } from 'expo-router';

import { useTheme } from '@/theme';

/** The root navigator. Screens sit on the theme's background, so no frame flashes white. */
export function RootStack() {
  const { colors } = useTheme();
  return (
    <Stack
      screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.background } }}
    />
  );
}
