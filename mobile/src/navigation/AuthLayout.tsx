import { Redirect, Stack } from 'expo-router';

import { LoadingState } from '@/components';
import { ROUTES } from '@/config/routes';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

/** The screens before sign-in; a signed-in user goes straight to Home. */
export function AuthLayout() {
  const status = useAuthStore((state) => state.status);
  const { colors } = useTheme();
  if (status === 'signedIn') return <Redirect href={ROUTES.home} />;
  if (status === 'restoring') return <LoadingState />;
  if (status === 'locked') return <Redirect href={ROUTES.unlock} />;
  return (
    <Stack
      screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.background } }}
    />
  );
}
