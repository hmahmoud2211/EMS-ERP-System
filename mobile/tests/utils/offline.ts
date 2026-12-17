import { onlineManager } from '@tanstack/react-query';
import * as SecureStore from 'expo-secure-store';

import { queryClient } from '@/api';
import type { SyncChange } from '@/offline';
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
export function syntheticChange(overrides: Partial<SyncChange> = {}): SyncChange {
  return {
    title: 'actions.save',
    lane: 'visits',
    method: 'POST',
    path: '/visits',
    refreshes: [['visits']],
    ...overrides,
    body: { note: 'synthetic', ...overrides.body },
  };
}
