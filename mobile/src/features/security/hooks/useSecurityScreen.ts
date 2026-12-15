import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useFormatters } from '@/localization';

import { useBiometricSetting } from './useBiometricSetting';

/**
 * Security (SCREEN_INVENTORY §2): the password, two-step verification, signed-in devices, and
 * biometric unlock where it is offered.
 */
export function useSecurityScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const user = useBootstrapQuery().data?.user;
  const biometric = useBiometricSetting();
  if (!user) return null;
  return {
    biometric,
    passwordChanged: user.password_changed_at
      ? t('security.passwordChanged', { date: format.date(user.password_changed_at) })
      : undefined,
    mfa: t(user.mfa_enabled ? 'security.mfa.on' : 'security.mfa.off'),
    openPassword: () => router.push(ROUTES.changePassword),
    openTwoStep: () => router.push(ROUTES.twoStep),
    openSessions: () => router.push(ROUTES.sessions),
  };
}
