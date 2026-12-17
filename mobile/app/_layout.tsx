import * as SplashScreen from 'expo-splash-screen';

import { AppStack } from '@/navigation/AppStack';
import { AppProviders, useAppReady } from '@/providers';

void SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const ready = useAppReady();
  if (!ready) return null;
  return (
    <AppProviders>
      <AppStack />
    </AppProviders>
  );
}
