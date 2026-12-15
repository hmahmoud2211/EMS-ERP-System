import { Stack } from 'expo-router';

import { useStackBase } from './useStackBase';

/** The root navigator. Screens sit on the theme's background, so no frame flashes white. */
export function RootStack() {
  const base = useStackBase();
  return <Stack screenOptions={{ headerShown: false, ...base }} />;
}
