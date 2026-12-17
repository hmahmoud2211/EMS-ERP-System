import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { type ActionItem, useToast } from '@/components';
import { useRecordAction } from '@/hooks/useRecordAction';
import { useRecordOption } from '@/hooks/useRecordOption';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { accountRolesApi } from '../api/structuresApi';
import { accountRoleKeys, accounts, useAccountRolesQuery } from './useFinanceQueries';

/** The organization's account for one role: chosen among those of the types the role allows. */
export function useAccountRoleScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const { role: code = '' } = useLocalSearchParams<{ role: string }>();
  const allowed = can('finance.accounts.manage');
  const query = useAccountRolesQuery(allowed);
  const role = query.data?.find((each) => each.role === code);
  const assign = useStepUpMutation(
    (accountId: string) => accountRolesApi.assign(code, accountId),
    [accountRoleKeys],
  );
  const clear = useRecordAction(() => accountRolesApi.assign(code, null), [accountRoleKeys]);
  const { form, formError, submitWith, unsaved } = useApiForm<{ account_id: string | null }>({
    schema: (translate) =>
      z.object({
        account_id: z
          .string()
          .nullable()
          .refine((id): boolean => id !== null, translate('validation.required')),
      }),
    defaultValues: { account_id: null },
    values: useMemo(() => role && { account_id: role.account?.id ?? null }, [role]),
    apiFields: ['account_id'],
  });
  const submit = submitWith(async ({ account_id }) => {
    await assign.mutateAsync(account_id ?? '');
    toast(t('records.done.saved'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  const title = role ? t(`finance.roles.names.${role.role}`) : t('finance.roles.one');
  const askToClear = async () => {
    const worked = await clear.run({
      send: null,
      confirm: {
        title: t('finance.roles.clearTitle', { role: title }),
        message: t('finance.roles.clearMessage'),
        confirmLabel: t('finance.roles.clear'),
        destructive: true,
      },
      done: t('finance.roles.cleared'),
    });
    if (worked && router.canGoBack()) router.back();
  };
  const actions: ActionItem[] = role?.account
    ? [
        {
          key: 'clear',
          label: t('finance.roles.clear'),
          icon: 'delete-outline',
          destructive: true,
          onPress: () => void askToClear(),
        },
      ]
    : [];
  return {
    control: form.control,
    types: role?.account_types.map((type) => t(`finance.types.${type}`)) ?? [],
    source: useMemo(
      () =>
        accounts.source(toOption, {
          account_type: role?.account_types,
          is_postable: true,
          status: 'active',
        }),
      [toOption, role],
    ),
    accountLabel: role?.account ? name(role.account.name_en, role.account.name_ar) : null,
    screen: {
      title,
      allowed,
      loading: role ? null : query,
      onSave: () => void submit(),
      saving: assign.isPending,
      unsaved,
      formError,
      actions,
    },
  };
}
