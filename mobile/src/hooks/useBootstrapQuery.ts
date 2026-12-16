import { useQuery } from '@tanstack/react-query';

import { fetchBootstrap } from '@/api';
import { KEPT_OFFLINE } from '@/offline';
import { useAuthStore } from '@/stores/authStore';

export const bootstrapKeys = {
  all: ['bootstrap'] as const,
  forOrganization: (organizationId: string | null) => ['bootstrap', organizationId] as const,
};

/**
 * The signed-in user's bootstrap for the active organization; idle while signed out. It is kept on
 * the device, so the app opens without a network (D-105).
 */
export function useBootstrapQuery() {
  const signedIn = useAuthStore((state) => state.status === 'signedIn');
  const organizationId = useAuthStore((state) => state.organizationId);
  return useQuery({
    queryKey: bootstrapKeys.forOrganization(organizationId),
    queryFn: ({ signal }) => fetchBootstrap(signal),
    enabled: signedIn,
    staleTime: 5 * 60_000,
    ...KEPT_OFFLINE,
  });
}
