import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRequestEmailVerificationMutation } from '@/features/auth';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { type TranslationKey, useFormatters } from '@/localization';

const ACCOUNT_TYPES: Record<string, TranslationKey> = {
  internal: 'profile.types.internal',
  external_customer: 'profile.types.external_customer',
  external_supplier: 'profile.types.external_supplier',
  service: 'profile.types.service',
};

/**
 * The signed-in user's own account (SCREEN_INVENTORY §2), from the bootstrap. The name and the
 * email are the administrator's; the user changes their phone here and the rest in Preferences.
 */
export function useProfileScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const toast = useToast();
  const user = useBootstrapQuery().data?.user;
  const resend = useRequestEmailVerificationMutation();
  if (!user) return null;
  const typeKey = ACCOUNT_TYPES[user.user_type];
  return {
    name: user.display_name,
    email: user.email,
    emailVerified: user.email_verified_at !== null,
    phone: user.phone,
    accountType: typeKey ? t(typeKey) : user.user_type,
    language:
      user.preferred_locale === 'ar' || user.preferred_locale === 'en'
        ? t(`language.names.${user.preferred_locale}`)
        : null,
    timeZone: user.timezone,
    lastSignIn: user.last_login_at ? format.dateTime(user.last_login_at) : null,
    passwordChanged: user.password_changed_at ? format.date(user.password_changed_at) : null,
    editContact: () => router.push(ROUTES.editContact),
    resendVerification: () =>
      resend.mutate(undefined, { onSuccess: () => toast(t('auth.verify.resent')) }),
    resending: resend.isPending,
    resendError: resend.error ? apiErrorMessage(resend.error, t) : null,
  };
}
