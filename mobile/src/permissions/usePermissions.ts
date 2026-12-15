import { useMemo } from 'react';

import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';

import {
  type GrantedPermissions,
  hasPermission,
  meetsRequirement,
  type PermissionRequirement,
} from './permissions';

const NONE: GrantedPermissions = {};

/**
 * The active organization's permissions, from the bootstrap (Rule §16). Hiding things is for
 * usability only: the API checks every request. Never compare roles.
 */
export function usePermissions() {
  const { data, isPending, isError } = useBootstrapQuery();
  const granted = data?.permissions ?? NONE;
  return useMemo(
    () => ({
      ready: data !== undefined,
      loading: isPending && !isError,
      can: (permission: string) => meetsRequirement(granted, { permission }),
      meets: (need: PermissionRequirement) => meetsRequirement(granted, need),
      /** Whether the organization uses a module, with its flag on (MODULE_REGISTRY §1). */
      moduleOn: (id: string) =>
        data !== undefined &&
        data.modules.includes(id) &&
        data.feature_flags[`module.${id}`] !== false,
      scopeOf: (permission: string): string | null =>
        hasPermission(granted, permission) ? (granted[permission] ?? null) : null,
    }),
    [data, granted, isPending, isError],
  );
}
