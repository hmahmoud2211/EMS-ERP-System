import { router } from 'expo-router';
import { useMemo } from 'react';

import type { ModuleEntry, NavigationCategory } from '@/config/modules';
import { useAccessibleModules } from '@/permissions';

export interface ModuleGroup {
  category: NavigationCategory;
  modules: ModuleEntry[];
}

/** The Work tab (MODULE_REGISTRY §3): the modules the user can open, grouped by category. */
export function useWorkScreen() {
  const modules = useAccessibleModules('work');
  const groups = useMemo(() => {
    const byCategory = new Map<NavigationCategory, ModuleEntry[]>();
    // Already sorted by category, then order.
    for (const entry of modules) {
      byCategory.set(entry.category, [...(byCategory.get(entry.category) ?? []), entry]);
    }
    return [...byCategory].map(([category, entries]): ModuleGroup => ({
      category,
      modules: entries,
    }));
  }, [modules]);
  return { groups, open: (entry: ModuleEntry) => router.push(entry.route) };
}
