import { Redirect } from 'expo-router';

import { LoadingState } from '@/components';
import { ROUTES } from '@/config/routes';
import { useAuthStore } from '@/stores/authStore';

import { AppStack } from './AppStack';

/** The screens before sign-in; a signed-in user goes straight to Home. */
export function AuthLayout() {
  const status = useAuthStore((state) => state.status);
  if (status === 'signedIn') return <Redirect href={ROUTES.home} />;
  if (status === 'restoring') return <LoadingState />;
  if (status === 'locked') return <Redirect href={ROUTES.unlock} />;
  return <AppStack />;
}
