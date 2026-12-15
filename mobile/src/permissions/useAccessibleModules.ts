import { useMemo } from 'react';

import { MODULES, type ModuleEntry, type ModulePlacement } from '@/config/modules';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';

import { accessibleModules } from './moduleAccess';

/** The modules the user can open in one place; empty until the bootstrap arrives. */
export function useAccessibleModules(
  placement: ModulePlacement,
  entries: readonly ModuleEntry[] = MODULES,
): ModuleEntry[] {
  const { data } = useBootstrapQuery();
  return useMemo(
    () => (data ? accessibleModules(entries, data, placement) : []),
    [data, entries, placement],
  );
}
