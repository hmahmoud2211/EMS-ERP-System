import { onlineManager } from '@tanstack/react-query';
import { addNetworkStateListener, getNetworkStateAsync, type NetworkState } from 'expo-network';
import { useEffect, useSyncExternalStore } from 'react';

// Unknown reachability counts as online: only a known loss of network is offline.
function isOnline(state: NetworkState): boolean {
  return state.isConnected !== false && state.isInternetReachable !== false;
}

/**
 * Tells TanStack Query when the device goes offline and back (Rule §19): queries pause instead of
 * failing, and refetch on reconnecting. Called once, by the app's providers.
 */
export function useNetworkStatus(): void {
  useEffect(() => {
    onlineManager.setEventListener((setOnline) => {
      void getNetworkStateAsync().then((state) => setOnline(isOnline(state)));
      const subscription = addNetworkStateListener((state) => setOnline(isOnline(state)));
      return () => subscription.remove();
    });
  }, []);
}

const subscribe = (onChange: () => void) => onlineManager.subscribe(onChange);
const snapshot = () => onlineManager.isOnline();

/** Whether the device has a network, for the offline banner. */
export function useIsOnline(): boolean {
  return useSyncExternalStore(subscribe, snapshot);
}
