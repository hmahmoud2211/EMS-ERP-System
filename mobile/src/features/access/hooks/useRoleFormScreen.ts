import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { accountTypeKey } from '@/constants/accountTypes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import type { RoleRead } from '../api/accessApi';
import {
  ACCOUNT_TYPES,
  EDIT_ROLE_SCHEMA,
  NEW_ROLE_SCHEMA,
  type RoleFormValues,
} from '../schemas/roleFormSchema';
import { useCreateRoleMutation, useUpdateRoleMutation } from './useAccessMutations';
import { roles } from './useAccessQueries';

const EMPTY: RoleFormValues = {
  code: '',
  name_en: '',
  name_ar: '',
  requires_mfa: false,
  user_type: 'internal',
};

function toValues(role: RoleRead): RoleFormValues {
  return {
    code: role.code,
    name_en: role.name_en ?? '',
    name_ar: role.name_ar ?? '',
    requires_mfa: role.requires_mfa,
    user_type: role.user_type,
  };
}

/**
 * A new role of this organization (`access.roles.create`), granting nothing until its
 * permissions are chosen; or a role's names and sign-in rule (`access.roles.update`, `/edit`).
 */
export function useRoleFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { roleId = '' } = useLocalSearchParams<{ roleId?: string }>();
  const editing = roleId !== '';
  const allowed = can(editing ? 'access.roles.update' : 'access.roles.create');
  const role = roles.useOne(roleId, editing && allowed);
  const create = useCreateRoleMutation();
  const update = useUpdateRoleMutation(roleId);
  const values = useMemo(() => (role.data ? toValues(role.data) : undefined), [role.data]);
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: editing ? EDIT_ROLE_SCHEMA : NEW_ROLE_SCHEMA,
    defaultValues: EMPTY,
    values,
    apiFields: ['code', 'name_en', 'name_ar', 'requires_mfa', 'user_type'],
  });
  const save = submitWith(async (input) => {
    const names = { name_en: orNull(input.name_en), name_ar: orNull(input.name_ar) };
    if (role.data) {
      await update.mutateAsync({
        version: role.data.version,
        ...names,
        requires_mfa: input.requires_mfa,
      });
      toast(t('access.roles.saved'));
      if (router.canGoBack()) return router.back();
      return router.replace({ pathname: ROUTES.role, params: { roleId } });
    }
    const { code, requires_mfa, user_type } = input;
    const created = await create.mutateAsync({
      code,
      ...names,
      requires_mfa,
      user_type,
      permissions: [],
    });
    toast(t('access.roles.created'));
    // Next, what it grants.
    router.replace({ pathname: ROUTES.rolePermissions, params: { roleId: created.id } });
  }, isStepUpCancelled);
  return {
    allowed,
    editing,
    title: t(editing ? 'access.roles.edit' : 'access.roles.new'),
    loading: editing && !role.data ? role : null,
    control: form.control,
    accountTypes: ACCOUNT_TYPES.map((value) => ({
      value,
      label: t(accountTypeKey(value) ?? 'profile.types.internal'),
    })),
    save: () => void save(),
    saving: create.isPending || update.isPending,
    unsaved,
    formError,
  };
}
