import type { Schema } from '@/api';

type Role = Schema<'RoleRead'>;

/** A synthetic role of the active organization (Rule §25), granting nothing unless told. */
export function syntheticRole(id: string, overrides: Partial<Role> = {}): Role {
  return {
    id,
    code: id,
    name_en: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
    name_ar: null,
    organization_id: 'org-1',
    template_code: null,
    is_system: false,
    requires_mfa: false,
    user_type: 'internal',
    version: 2,
    permissions: [],
    created_at: '2026-01-01T12:00:00Z',
    updated_at: '2026-01-01T12:00:00Z',
    ...overrides,
  };
}

function permission(
  code: string,
  description: string,
  { sensitive = false, reach = true } = {},
): Schema<'PermissionRead'> {
  const [moduleId = '', resource = '', action = ''] = code.split('.');
  return {
    id: `p-${code}`,
    code,
    module_id: moduleId,
    resource,
    action,
    description_en: description,
    description_ar: 'صلاحية تجريبية',
    is_sensitive: sensitive,
    scope_applicable: reach,
  };
}

/** A small catalogue in the API's order: by code. */
export const CATALOGUE = [
  permission('audit.view', 'View the audit trail', { sensitive: true }),
  permission('users.create', 'Create accounts', { reach: false }),
  permission('users.view', 'View accounts'),
];
