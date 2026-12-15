/** Each permission held in the active organization, with its data scope (PERMISSIONS §3). */
export type GrantedPermissions = Readonly<Record<string, string>>;

export function hasPermission(granted: GrantedPermissions, permission: string): boolean {
  return Object.prototype.hasOwnProperty.call(granted, permission);
}

export function hasAnyPermission(granted: GrantedPermissions, permissions: readonly string[]) {
  return permissions.some((permission) => hasPermission(granted, permission));
}

export function hasAllPermissions(granted: GrantedPermissions, permissions: readonly string[]) {
  return permissions.every((permission) => hasPermission(granted, permission));
}

/** What a screen or component asks for: one permission, any of several, or all of several. */
export interface PermissionRequirement {
  permission?: string;
  anyOf?: readonly string[];
  allOf?: readonly string[];
}

/** Whether `granted` meets every part of the requirement; an empty requirement is met. */
export function meetsRequirement(
  granted: GrantedPermissions,
  need: PermissionRequirement,
): boolean {
  if (need.permission !== undefined && !hasPermission(granted, need.permission)) return false;
  if (need.anyOf !== undefined && !hasAnyPermission(granted, need.anyOf)) return false;
  return need.allOf === undefined || hasAllPermissions(granted, need.allOf);
}
