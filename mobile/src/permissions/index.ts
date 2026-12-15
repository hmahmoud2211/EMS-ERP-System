export { CanAccess, type CanAccessProps } from './CanAccess';
export { accessibleModules, canOpenModule } from './moduleAccess';
export { PermissionGuard, type PermissionGuardProps } from './PermissionGuard';
export {
  type GrantedPermissions,
  hasAllPermissions,
  hasAnyPermission,
  hasPermission,
  meetsRequirement,
  type PermissionRequirement,
} from './permissions';
export { useAccessibleModules } from './useAccessibleModules';
export { usePermissions } from './usePermissions';
