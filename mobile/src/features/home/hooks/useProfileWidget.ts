import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import { useSessionSummary } from '@/hooks/useSessionSummary';

/** Who is signed in; opens the profile. Home's heading already names the organization. */
export function useProfileWidget() {
  const summary = useSessionSummary();
  if (!summary) return null;
  return {
    name: summary.displayName,
    email: summary.email,
    open: () => router.push(ROUTES.profile),
  };
}
