import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useSessionsQuery } from '@/features/security';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useFormatters } from '@/localization';

/** The account's protection at a glance: MFA, the email, and the devices signed in. */
export function useSecurityWidget() {
  const format = useFormatters();
  const user = useBootstrapQuery().data?.user;
  const sessions = useSessionsQuery();
  return {
    mfaOn: user?.mfa_enabled ?? false,
    emailVerified: (user?.email_verified_at ?? null) !== null,
    devices: sessions.data ? format.number(sessions.data.items.length) : null,
    loading: sessions.isPending,
    error: sessions.error,
    retry: () => void sessions.refetch(),
    open: () => router.push(ROUTES.security),
  };
}
