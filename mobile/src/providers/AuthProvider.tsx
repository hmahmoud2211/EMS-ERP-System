import { type ReactNode, useEffect } from 'react';

import { api } from '@/api';
import { useAuthStore } from '@/stores/authStore';

import { apiSession, restoreSession } from './session';

/** Connects the session to the API client and restores it once at start (ARCHITECTURE §5). */
export function AuthProvider({ children }: { children: ReactNode }) {
  useEffect(() => {
    const disconnect = api.connect({
      session: apiSession,
      onUpgradeRequired: () => useAuthStore.setState({ upgradeRequired: true }),
    });
    void restoreSession();
    return disconnect;
  }, []);
  return children;
}
