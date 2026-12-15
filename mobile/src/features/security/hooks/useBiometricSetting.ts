import { useMutation, useQuery } from '@tanstack/react-query';
import * as LocalAuthentication from 'expo-local-authentication';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { BIOMETRIC_UNLOCK_FLAG } from '@/constants/featureFlags';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { disableBiometricLock, enableBiometricLock } from '@/providers/biometricLock';
import { useAuthStore } from '@/stores/authStore';

const CANCELLED = new Set(['user_cancel', 'system_cancel', 'app_cancel']);

class NotConfirmed extends Error {
  constructor(readonly cancelled: boolean) {
    super('biometrics_not_confirmed');
  }
}

/**
 * Opt-in biometric unlock (SECURITY §3.8, D-085), offered while the organization allows it and
 * the device has strong biometrics enrolled, as a key bound to them needs. Turning it on is
 * confirmed with the biometrics; it stays offered while on, so it can be turned off.
 */
export function useBiometricSetting() {
  const { t } = useTranslation();
  const toast = useToast();
  const allowed = useBootstrapQuery().data?.feature_flags[BIOMETRIC_UNLOCK_FLAG] === true;
  const on = useAuthStore((state) => state.biometricLock);
  const strong = useQuery({
    queryKey: ['device', 'biometrics'],
    queryFn: async () =>
      (await LocalAuthentication.getEnrolledLevelAsync()) ===
      LocalAuthentication.SecurityLevel.BIOMETRIC_STRONG,
    enabled: allowed,
  });
  const change = useMutation({
    mutationFn: async (next: boolean) => {
      if (!next) return disableBiometricLock();
      const prompt = t('security.biometric.prompt');
      const check = await LocalAuthentication.authenticateAsync({
        promptMessage: prompt,
        cancelLabel: t('actions.cancel'),
        disableDeviceFallback: true,
      });
      if (!check.success) throw new NotConfirmed(CANCELLED.has(check.error));
      return enableBiometricLock(prompt);
    },
    onSuccess: (_, next) => toast(t(next ? 'security.biometric.on' : 'security.biometric.off')),
    onError: (error) => {
      if (!(error instanceof NotConfirmed && error.cancelled))
        toast(t('security.biometric.failed'));
    },
  });
  if (!on && !(allowed && strong.data === true)) return null;
  return {
    value: on,
    saving: change.isPending,
    onValueChange: (next: boolean) => change.mutate(next),
  };
}
