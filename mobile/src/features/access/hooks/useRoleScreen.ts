import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { type ActionItem, useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { accountTypeKey } from '@/constants/accountTypes';
import { useConfirm } from '@/hooks/useConfirm';
import { useModuleTitle } from '@/hooks/useModuleTitle';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { byModule, canChangeRole, roleKind, roleName } from '../utils/roles';
import { usePermissionCatalogue, roles } from './useAccessQueries';
import { useDeleteRoleMutation } from './useAccessMutations';

/** One role: what it is and every permission it grants, by module (`access.roles.view`). */
export function useRoleScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const moduleTitle = useModuleTitle();
  const toast = useToast();
  const confirm = useConfirm();
  const { can, scopeOf } = usePermissions();
  const { roleId = '' } = useLocalSearchParams<{ roleId: string }>();
  const allowed = can('access.roles.view');
  const query = roles.useOne(roleId, allowed);
  const catalogue = usePermissionCatalogue(allowed);
  const remove = useDeleteRoleMutation(roleId);
  const role = query.data;
  if (!role) return { allowed, query, role: null };
  const kind = roleKind(role);
  const title = roleName(role, name);
  const grants = new Map(role.permissions.map((grant) => [grant.permission, grant.data_scope]));
  const granted = (catalogue.data ?? []).filter((permission) => grants.has(permission.code));
  const deleteRole = async () => {
    const confirmed = await confirm({
      title: t('access.role.deleteTitle', { name: title }),
      message: t('access.role.deleteMessage'),
      confirmLabel: t('actions.delete'),
      destructive: true,
    });
    if (!confirmed) return;
    await remove.mutateAsync(undefined).then(
      () => {
        toast(t('access.roles.deleted'));
        if (router.canGoBack()) router.back();
        else router.replace(ROUTES.roles);
      },
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };
  const changeable = canChangeRole(role, scopeOf('access.roles.update'));
  const open = (pathname: string) => () => router.push({ pathname, params: { roleId } });
  const actions: (ActionItem | false)[] = [
    changeable && {
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: open(ROUTES.editRole),
    },
    changeable && {
      key: 'permissions',
      label: t('access.role.editPermissions'),
      icon: 'shield-key-outline',
      onPress: open(ROUTES.rolePermissions),
    },
    can('access.roles.delete') &&
      kind === 'custom' && {
        key: 'delete',
        label: t('actions.delete'),
        icon: 'delete-outline',
        destructive: true,
        onPress: () => void deleteRole(),
      },
  ];
  const typeKey = accountTypeKey(role.user_type);
  return {
    allowed,
    query,
    role: {
      title,
      code: role.code,
      kind: t(`access.role.${kind}`),
      readOnly: kind === 'system',
      requiresMfa: role.requires_mfa,
      userType: typeKey ? t(typeKey) : role.user_type,
      catalogue,
      sections: byModule(granted).map((section) => ({
        title: moduleTitle(section.moduleId),
        rows: section.data.map((permission) => ({
          key: permission.code,
          title: name(permission.description_en, permission.description_ar),
          reach: permission.scope_applicable
            ? t(`access.scopes.${grants.get(permission.code) ?? 'organization'}`)
            : undefined,
        })),
      })),
      actions: actions.filter((action) => action !== false),
    },
  };
}
