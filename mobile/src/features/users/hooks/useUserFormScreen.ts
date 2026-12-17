import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import type { UserRead } from '../api/usersApi';
import { EDIT_USER_SCHEMA, NEW_USER_SCHEMA, type UserFormValues } from '../schemas/userFormSchemas';
import { useCreateUserMutation, useUpdateUserMutation } from './useUserMutations';
import { useUserQuery } from './useUserQueries';

const EMPTY: UserFormValues = {
  email: '',
  display_name: '',
  phone: '',
  preferred_locale: 'default',
  password: '',
  must_change_password: true,
};

function toValues(user: UserRead): UserFormValues {
  const locale = user.preferred_locale ?? 'default';
  return {
    ...EMPTY,
    email: user.email,
    display_name: user.display_name,
    phone: user.phone ?? '',
    preferred_locale: locale,
  };
}

function accountOf(values: UserFormValues) {
  const locale = values.preferred_locale === 'default' ? null : values.preferred_locale;
  return {
    email: values.email,
    display_name: values.display_name,
    phone: orNull(values.phone),
    preferred_locale: locale,
  };
}

/** A new account (`users.create`), or an account's details (`users.update`, `/edit`). */
export function useUserFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { userId = '' } = useLocalSearchParams<{ userId?: string }>();
  const editing = userId !== '';
  const allowed = can(editing ? 'users.update' : 'users.create');
  const user = useUserQuery(userId, editing && allowed);
  const create = useCreateUserMutation();
  const update = useUpdateUserMutation(userId);
  const values = useMemo(() => (user.data ? toValues(user.data) : undefined), [user.data]);
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: editing ? EDIT_USER_SCHEMA : NEW_USER_SCHEMA,
    defaultValues: EMPTY,
    values,
    apiFields: ['email', 'display_name', 'phone', 'preferred_locale', 'password'],
  });
  const save = submitWith(async (input) => {
    if (user.data) {
      await update.mutateAsync({ version: user.data.version, ...accountOf(input) });
      toast(t('users.saved'));
      if (router.canGoBack()) return router.back();
      return router.replace({ pathname: ROUTES.user, params: { userId } });
    }
    const { password, must_change_password } = input;
    const created = await create.mutateAsync({
      ...accountOf(input),
      password,
      must_change_password,
    });
    toast(t('users.created'));
    router.replace({ pathname: ROUTES.user, params: { userId: created.id } });
  }, isStepUpCancelled);
  return {
    allowed,
    editing,
    title: t(editing ? 'users.edit' : 'users.new'),
    // An edited account shows its form once it loads.
    loading: editing && !user.data ? user : null,
    control: form.control,
    languages: [
      { value: 'default' as const, label: t('users.fields.languageDefault') },
      { value: 'en' as const, label: t('language.names.en') },
      { value: 'ar' as const, label: t('language.names.ar') },
    ],
    save: () => void save(),
    saving: create.isPending || update.isPending,
    unsaved,
    formError,
  };
}
