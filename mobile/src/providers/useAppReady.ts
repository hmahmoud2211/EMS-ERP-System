import { useFonts } from 'expo-font';
import * as SplashScreen from 'expo-splash-screen';
import { useEffect } from 'react';

import { usePreferencesHydrated } from '@/stores/usePreferencesHydrated';
import { FONT_ASSETS } from '@/theme';

/**
 * True once the fonts and the saved preferences are loaded; the splash screen stays up until
 * then. A font that fails to load falls back to the system font rather than blocking the app.
 */
export function useAppReady(): boolean {
  const [fontsLoaded, fontError] = useFonts(FONT_ASSETS);
  const hydrated = usePreferencesHydrated();
  const ready = (fontsLoaded || fontError !== null) && hydrated;
  useEffect(() => {
    if (ready) void SplashScreen.hideAsync();
  }, [ready]);
  return ready;
}
