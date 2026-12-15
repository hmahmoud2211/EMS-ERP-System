import { useEffect } from 'react';

import { BIOMETRIC_UNLOCK_FLAG } from '@/constants/featureFlags';
import type { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { disableBiometricLock } from '@/providers/biometricLock';
import { useAuthStore } from '@/stores/authStore';

/**
 * Keeps biometric unlock to what the organization allows: with `auth.biometric_unlock` off, a
 * device that turned it on drops it once the bootstrap says so. The flag can't be read before
 * the session is unlocked, so it applies from that start on.
 */
export function useBiometricPolicy(query: ReturnType<typeof useBootstrapQuery>): void {
  const locked = useAuthStore((state) => state.biometricLock);
  const allowed = query.data?.feature_flags[BIOMETRIC_UNLOCK_FLAG];
  useEffect(() => {
    if (locked && allowed === false) void disableBiometricLock();
  }, [locked, allowed]);
}
