import type { ReactNode } from 'react';

import { AccessDeniedState, ErrorState, LoadingState, OfflineState } from '@/components';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';

import { meetsRequirement, type PermissionRequirement } from './permissions';

export interface PermissionGuardProps extends PermissionRequirement {
  children: ReactNode;
}

/** A whole screen behind permissions: loading, error, and access-denied states included. */
export function PermissionGuard({ children, ...need }: PermissionGuardProps) {
  const { data, error, refetch, fetchStatus } = useBootstrapQuery();
  if (data) return meetsRequirement(data.permissions, need) ? children : <AccessDeniedState />;
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (fetchStatus === 'paused') return <OfflineState />;
  return <LoadingState />;
}
