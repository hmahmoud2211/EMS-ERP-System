import { focusManager, onlineManager } from '@tanstack/react-query';
import { useEffect } from 'react';

import { useAuthStore } from '@/stores/authStore';

import { keepQueries } from './queryKeeper';
import { stopTimer, syncDue, syncNow } from './syncRunner';

/**
 * Keeps the answers marked for offline use, and sends what is waiting when the user signs in,
 * the network is back, or the app returns to the foreground. Called once, by the app's providers.
 */
export function useOfflineSync(): void {
  const signedIn = useAuthStore((state) => state.status === 'signedIn');
  useEffect(() => keepQueries(), []);
  useEffect(() => {
    if (!signedIn) return undefined;
    void syncNow();
    const stops = [
      onlineManager.subscribe((online) => online && void syncNow()),
      focusManager.subscribe((focused) => focused && void syncDue()),
    ];
    return () => {
      for (const stop of stops) stop();
      stopTimer();
    };
  }, [signedIn]);
}
