import type { Bootstrap } from '@/api';
import { type ModuleEntry, type ModulePlacement, NAVIGATION_CATEGORIES } from '@/config/modules';

import { hasAnyPermission } from './permissions';

type Access = Pick<Bootstrap, 'modules' | 'feature_flags' | 'permissions'>;

/**
 * Whether the app shows a module (MODULE_REGISTRY §1): the organization has it, its flag is on,
 * and the user holds one of its entry permissions, if it has any. Being in the registry is the
 * fourth condition.
 */
export function canOpenModule(entry: ModuleEntry, access: Access): boolean {
  if (!access.modules.includes(entry.id)) return false;
  if (entry.featureFlag !== undefined && access.feature_flags[entry.featureFlag] !== true) {
    return false;
  }
  const { entryPermissions } = entry;
  return entryPermissions.length === 0 || hasAnyPermission(access.permissions, entryPermissions);
}

/** The modules for one place in the app, by category and then by order. */
export function accessibleModules(
  entries: readonly ModuleEntry[],
  access: Access,
  placement: ModulePlacement,
): ModuleEntry[] {
  return entries
    .filter((entry) => entry.placement === placement && canOpenModule(entry, access))
    .sort(
      (a, b) =>
        NAVIGATION_CATEGORIES[a.category] - NAVIGATION_CATEGORIES[b.category] || a.order - b.order,
    );
}
