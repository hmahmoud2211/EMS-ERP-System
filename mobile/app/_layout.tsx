import * as SplashScreen from 'expo-splash-screen';

import { RootStack } from '@/navigation/RootStack';
import { AppProviders, useAppReady } from '@/providers';

void SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const ready = useAppReady();
  if (!ready) return null;
  return (
    <AppProviders>
      <RootStack />
    </AppProviders>
  );
}
