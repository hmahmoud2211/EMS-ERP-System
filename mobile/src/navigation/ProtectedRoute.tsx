import { Redirect, Stack, usePathname } from 'expo-router';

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

import { useActiveOrganization } from './useActiveOrganization';
import { useBiometricPolicy } from './useBiometricPolicy';
import { useStackHeader } from './useStackHeader';

const NO_HEADER = { headerShown: false };

/**
 * Everything behind sign-in (MODULE_REGISTRY §3): no session goes to sign-in, nothing shows
 * until the bootstrap has the permissions, and a required password change comes first. The API
 * still checks every request.
 */
export function ProtectedRoute() {
  const status = useAuthStore((state) => state.status);
  const upgradeRequired = useAuthStore((state) => state.upgradeRequired);
  const bootstrap = useBootstrapQuery();
  const pathname = usePathname();
  const header = useStackHeader();
  useActiveOrganization(bootstrap);
  useBiometricPolicy(bootstrap);
  if (status === 'signedOut') return <Redirect href={ROUTES.login} />;
  if (status === 'unreachable') return <Redirect href={ROUTES.startup} />;
  if (status === 'locked') return <Redirect href={ROUTES.unlock} />;
  if (upgradeRequired) {
    return (
      <ScreenContainer centered>
        <UpgradeRequiredState />
      </ScreenContainer>
    );
  }
  if (bootstrap.data) {
    // A password change the administrator asked for comes before anything else (SECURITY §3).
    const mustChange = bootstrap.data.password_change_required;
    const onChangeScreen = pathname === ROUTES.changePasswordRequired;
    if (mustChange && !onChangeScreen) return <Redirect href={ROUTES.changePasswordRequired} />;
    if (!mustChange && onChangeScreen) return <Redirect href={ROUTES.home} />;
    return (
      <Stack screenOptions={header}>
        <Stack.Screen name="(tabs)" options={NO_HEADER} />
        <Stack.Screen name="change-password-required" options={NO_HEADER} />
      </Stack>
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
