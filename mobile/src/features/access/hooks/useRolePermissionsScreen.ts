import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useModuleTitle } from '@/hooks/useModuleTitle';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { DataScope, PermissionRead } from '../api/accessApi';
import type { PermissionRowModel } from '../components/PermissionRow';
import {
  byModule,
  canChangeRole,
  NO_REACH,
  reachChoices,
  roleKind,
  roleName,
} from '../utils/roles';
import { usePermissionCatalogue, roles } from './useAccessQueries';
import { useUpdateRoleMutation } from './useAccessMutations';

type Grants = Readonly<Record<string, DataScope>>;

// A permission switched on starts at the narrowest reach; the administrator widens it.
const FIRST_REACH: DataScope = 'own';

/** What a role grants, permission by permission, saved together (`access.roles.update`). */
export function useRolePermissionsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const moduleTitle = useModuleTitle();
  const toast = useToast();
  const { scopeOf } = usePermissions();
  const { roleId = '' } = useLocalSearchParams<{ roleId: string }>();
  const updateScope = scopeOf('access.roles.update');
  const role = roles.useOne(roleId, updateScope !== null);
  const catalogue = usePermissionCatalogue(updateScope !== null);
  const update = useUpdateRoleMutation(roleId);
  const [draft, setDraft] = useState<Grants | null>(null);
  const [search, setSearch] = useState('');
  const allowed = updateScope !== null && (!role.data || canChangeRole(role.data, updateScope));
  const title = role.data ? roleName(role.data, name) : t('access.editor.title');
  if (!role.data || !catalogue.data) {
    return { allowed, title, loading: role.data ? catalogue : role, editor: null };
  }
  const { version } = role.data;
  const grants: Grants =
    draft ?? Object.fromEntries(role.data.permissions.map((g) => [g.permission, g.data_scope]));
  const change = (code: string, reach: DataScope | null) => {
    const next = { ...grants };
    if (reach === null) delete next[code];
    else next[code] = reach;
    setDraft(next);
  };
  const toRow = (permission: PermissionRead): PermissionRowModel => {
    const { code } = permission;
    const granted = code in grants;
    const fresh = permission.scope_applicable ? FIRST_REACH : NO_REACH;
    return {
      code,
      title: name(permission.description_en, permission.description_ar),
      sensitive: permission.is_sensitive,
      granted,
      toggle: (on) => change(code, on ? fresh : null),
      reach: granted && permission.scope_applicable ? (grants[code] ?? fresh) : null,
      setReach: (reach) => change(code, reach),
    };
  };
  const term = search.trim().toLocaleLowerCase();
  const matches = catalogue.data.filter(
    (p) =>
      term === '' ||
      [p.code, p.description_en, p.description_ar].some((text) =>
        text?.toLocaleLowerCase().includes(term),
      ),
  );
  const save = async () => {
    const permissions = Object.entries(grants).map(([permission, data_scope]) => ({
      permission,
      data_scope,
    }));
    await update.mutateAsync({ version, permissions }).then(
      () => {
        toast(t('access.editor.saved'));
        if (router.canGoBack()) return router.back();
        router.replace({ pathname: ROUTES.role, params: { roleId } });
      },
      (error: unknown) => {
        if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
      },
    );
  };
  return {
    allowed,
    title,
    loading: null,
    editor: {
      search: { value: search, onChange: setSearch },
      count: t('access.editor.granted', { count: Object.keys(grants).length }),
      reaches: reachChoices(roleKind(role.data)).map((value) => ({
        value,
        label: t(`access.scopes.${value}`),
      })),
      sections: byModule(matches).map((section) => ({
        title: moduleTitle(section.moduleId),
        data: section.data.map(toRow),
      })),
      save: () => void save(),
      saving: update.isPending,
      changed: draft !== null,
    },
  };
}
