import { Redirect, Stack } from 'expo-router';

import {
  ErrorState,
  LoadingState,
  OfflineState,
  ScreenContainer,
  UpgradeRequiredState,
} from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

import { useActiveOrganization } from './useActiveOrganization';

/**
 * Everything behind sign-in (MODULE_REGISTRY §3): no session goes to sign-in, and nothing shows
 * until the bootstrap has the permissions. The API still checks every request.
 */
export function ProtectedRoute() {
  const status = useAuthStore((state) => state.status);
  const upgradeRequired = useAuthStore((state) => state.upgradeRequired);
  const bootstrap = useBootstrapQuery();
  const { colors } = useTheme();
  useActiveOrganization(bootstrap);
  if (status === 'signedOut') return <Redirect href={ROUTES.login} />;
  if (status === 'unreachable') return <Redirect href={ROUTES.startup} />;
  if (upgradeRequired) {
    return (
      <ScreenContainer centered>
        <UpgradeRequiredState />
      </ScreenContainer>
    );
  }
  if (bootstrap.data) {
    return (
      <Stack
        screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.background } }}
      />
    );
  }
  if (bootstrap.error) {
    return (
      <ScreenContainer>
        <ErrorState error={bootstrap.error} onRetry={() => void bootstrap.refetch()} />
      </ScreenContainer>
    );
  }
  if (bootstrap.fetchStatus === 'paused') {
    return (
      <ScreenContainer centered>
        <OfflineState />
      </ScreenContainer>
    );
  }
  return <LoadingState />;
}
