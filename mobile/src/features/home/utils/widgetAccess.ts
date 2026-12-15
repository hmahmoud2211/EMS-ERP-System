import type { Bootstrap } from '@/api';
import { meetsRequirement, type PermissionRequirement } from '@/permissions';

/** What a widget needs before Home shows it (Rule §4); the API still checks each request. */
export interface WidgetRequirement {
  permissions?: PermissionRequirement;
  /** A module the organization must have on. */
  module?: string;
  /** A feature flag that must be on. */
  flag?: string;
}

type Access = Pick<Bootstrap, 'modules' | 'feature_flags' | 'permissions'>;

export function canShowWidget(requires: WidgetRequirement | undefined, access: Access): boolean {
  if (!requires) return true;
  if (requires.module !== undefined && !access.modules.includes(requires.module)) return false;
  if (requires.flag !== undefined && access.feature_flags[requires.flag] !== true) return false;
  return meetsRequirement(access.permissions, requires.permissions ?? {});
}
