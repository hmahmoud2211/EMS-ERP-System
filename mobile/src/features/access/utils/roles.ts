import type { DataScope, PermissionRead, RoleListItem } from '../api/accessApi';

export type RoleKind = 'system' | 'template' | 'custom';

/** Built in (read-only), a group-wide template, or the active organization's own role. */
export function roleKind(role: Pick<RoleListItem, 'is_system' | 'organization_id'>): RoleKind {
  if (role.is_system) return 'system';
  return role.organization_id === null ? 'template' : 'custom';
}

/**
 * Whether the user may change the role (PERMISSIONS §6): never a built-in one, and a group
 * template only with an `all`-scope grant. The API checks it again.
 */
export function canChangeRole(
  role: Pick<RoleListItem, 'is_system' | 'organization_id'>,
  updateScope: string | null,
): boolean {
  const kind = roleKind(role);
  if (updateScope === null || kind === 'system') return false;
  return kind === 'custom' || updateScope === 'all';
}

/** A role's name in the interface language, or its code when it has no name. */
export function roleName(
  role: Pick<RoleListItem, 'code' | 'name_en' | 'name_ar'>,
  name: (english: string | null, arabic: string | null) => string,
): string {
  return role.name_en || role.name_ar ? name(role.name_en, role.name_ar) : role.code;
}

/** The reaches a grant may have: `all` only in a group template (D-072). */
export function reachChoices(kind: RoleKind): DataScope[] {
  const reaches: DataScope[] = ['own', 'team', 'project', 'department', 'branch', 'organization'];
  return kind === 'template' ? [...reaches, 'all'] : reaches;
}

// A permission without a reach still needs one in the request; the API ignores it.
export const NO_REACH: DataScope = 'organization';

export interface PermissionSection {
  moduleId: string;
  data: PermissionRead[];
}

/** The catalogue grouped by module, in the catalogue's order. */
export function byModule(permissions: readonly PermissionRead[]): PermissionSection[] {
  const sections = new Map<string, PermissionRead[]>();
  for (const permission of permissions) {
    const section = sections.get(permission.module_id) ?? [];
    section.push(permission);
    sections.set(permission.module_id, section);
  }
  return [...sections].map(([moduleId, data]) => ({ moduleId, data }));
}
