import { onlineManager, type QueryKey } from '@tanstack/react-query';
import * as SecureStore from 'expo-secure-store';

import { queryClient } from '@/api';
import { resetAuthState, useAuthStore } from '@/stores/authStore';

import { ORG_ID } from './bootstrap';
import { resetOfflineFiles } from './fakeSqlite';

/** Signed in, with nothing on the device: the state before a test of the offline parts. */
export function signedInDevice(): void {
  (SecureStore as unknown as { __reset: () => void }).__reset();
  resetOfflineFiles();
  queryClient.clear();
  onlineManager.setOnline(true);
  resetAuthState(null);
  useAuthStore.setState({ status: 'signedIn', accessToken: 'access-1', organizationId: ORG_ID });
}

/** A change of a record, as an approved offline workflow makes one. */
export function syntheticChange(overrides: { path?: string; lane?: string; body?: object } = {}) {
  return {
    title: 'actions.save',
    lane: overrides.lane ?? 'visits',
    method: 'POST',
    path: overrides.path ?? '/visits',
    body: { note: 'synthetic', ...overrides.body },
    refreshes: [['visits']] as QueryKey[],
  } as const;
}
