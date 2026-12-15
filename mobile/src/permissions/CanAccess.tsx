import type { ReactNode } from 'react';

import type { PermissionRequirement } from './permissions';
import { usePermissions } from './usePermissions';

export interface CanAccessProps extends PermissionRequirement {
  children: ReactNode;
  /** Shown instead, when the permission is missing; nothing by default. */
  fallback?: ReactNode;
}

/** Shows its children only when the user holds the permissions: for buttons and sections. */
export function CanAccess({ children, fallback = null, ...need }: CanAccessProps) {
  const { meets } = usePermissions();
  return meets(need) ? children : fallback;
}
