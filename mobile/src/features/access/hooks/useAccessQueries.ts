import { useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { resourceQueries, useInfiniteListQuery } from '@/api';
import { useRecordOption } from '@/hooks/useRecordOption';

import { accessApi, rolesApi } from '../api/accessApi';

export const roles = resourceQueries('roles', rolesApi);

export const accessKeys = {
  permissions: ['permissions'] as const,
  assignments: (userId: string) => ['role-assignments', userId] as const,
};

/** The permission catalogue; it changes only when the API is upgraded. */
export function usePermissionCatalogue(enabled = true) {
  return useQuery({
    queryKey: accessKeys.permissions,
    queryFn: ({ signal }) => accessApi.permissions(signal),
    staleTime: 60 * 60 * 1000,
    enabled,
  });
}

export function useAssignmentsQuery(userId: string, enabled: boolean) {
  return useInfiniteListQuery({
    queryKey: accessKeys.assignments(userId),
    fetchPage: (request) => accessApi.assignments(userId, request),
    enabled,
  });
}

/** Roles to pick from, by name in the interface language, with their code. */
export function useRoleSource() {
  const toOption = useRecordOption();
  return useMemo(() => roles.source(toOption), [toOption]);
}
