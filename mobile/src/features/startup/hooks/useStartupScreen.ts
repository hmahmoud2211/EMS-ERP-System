import Constants from 'expo-constants';

export interface StartupScreenState {
  appName: string;
}

/** What the startup screen shows while the app gets ready. Session restore joins it in P1-20. */
export function useStartupScreen(): StartupScreenState {
  return { appName: Constants.expoConfig?.name ?? '' };
}
