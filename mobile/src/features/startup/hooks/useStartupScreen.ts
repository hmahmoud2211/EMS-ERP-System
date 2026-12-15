import Constants from 'expo-constants';

import { renewSession } from '@/providers/session';
import { type AuthStatus, useAuthStore } from '@/stores/authStore';

export interface StartupScreenState {
  appName: string;
  status: AuthStatus;
  upgradeRequired: boolean;
  retry: () => void;
}

/** The first screen: it waits for the saved session, then hands over to sign-in or Home. */
export function useStartupScreen(): StartupScreenState {
  const status = useAuthStore((state) => state.status);
  const upgradeRequired = useAuthStore((state) => state.upgradeRequired);
  return {
    appName: Constants.expoConfig?.name ?? '',
    status,
    upgradeRequired,
    // Offline after an unlock too: the retry doesn't ask for the biometrics again.
    retry: () => void renewSession(),
  };
}
