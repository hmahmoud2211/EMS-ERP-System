import { useEffect } from 'react';

import { isApiError, queryClient } from '@/api';
import { bootstrapKeys, useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { adoptOrganization, switchOrganization } from '@/providers/session';
import { useAuthStore } from '@/stores/authStore';

/**
 * Settles the active organization: a new session keeps the one the API chose, and one the user
 * can no longer reach (`403`) falls back to the API's default.
 */
export function useActiveOrganization(query: ReturnType<typeof useBootstrapQuery>): void {
  const organizationId = useAuthStore((state) => state.organizationId);
  const { data, error } = query;
  useEffect(() => {
    const chosen = data?.active_organization_id;
    if (data && organizationId === null && chosen) {
      // The answer already belongs to that organization: keep it instead of asking again.
      queryClient.setQueryData(bootstrapKeys.forOrganization(chosen), data);
      void adoptOrganization(chosen);
    }
  }, [data, organizationId]);
  useEffect(() => {
    if (organizationId !== null && isApiError(error) && error.code === 'permission_denied') {
      void switchOrganization(null);
    }
  }, [error, organizationId]);
}
