import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { unlockSession } from '@/providers/biometricLock';
import { endSession } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';

/**
 * Biometric unlock at start (SECURITY §3.8, D-085): asks once as the screen opens, then on each
 * press. Signing in with the password instead forgets the saved session on this device, without
 * using its token: the API ends it when it goes idle, or from another device's session list.
 */
export function useUnlockScreen() {
  const { t } = useTranslation();
  const status = useAuthStore((state) => state.status);
  const [unlocking, setUnlocking] = useState(false);
  const [failed, setFailed] = useState(false);
  const asked = useRef(false);

  const unlock = useCallback(async () => {
    setUnlocking(true);
    setFailed(false);
    const result = await unlockSession(t('auth.unlock.prompt'));
    setUnlocking(false);
    setFailed(result === 'failed');
  }, [t]);

  useEffect(() => {
    // Once per opening: the ref keeps StrictMode's second run from asking again.
    if (asked.current || status !== 'locked') return;
    asked.current = true;
    void unlock();
  }, [status, unlock]);

  return {
    status,
    unlocking,
    failed,
    unlock: () => void unlock(),
    usePassword: () => void endSession('signed_out'),
  };
}
