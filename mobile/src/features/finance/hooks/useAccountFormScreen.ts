import { router } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useCurrencyOptions } from '@/features/settings';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordOption } from '@/hooks/useRecordOption';
import { useStatusActions } from '@/hooks/useStatusActions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { accountsApi, type AccountType } from '../api/structuresApi';
import { ACCOUNT_TYPES, subtypesOf } from '../constants/accountTypes';
import {
  type AccountValues,
  createAccountSchema,
  EMPTY_ACCOUNT,
  toAccountBody,
  toAccountValues,
} from '../schemas/accountSchema';
import { accountRoleKeys, accounts } from './useFinanceQueries';

const MANAGE = 'finance.accounts.manage';
type Body = ReturnType<typeof toAccountBody>;

// An account keeps its type, as the whole branch of the tree has the same one.
const send = {
  create: (body: Body, headers?: Record<string, string>) => accountsApi.create(body, headers),
  update: (id: string, { account_type: _type, ...body }: Body & { version: number }) =>
    accountsApi.update(id, body),
};

function backToTree() {
  if (router.canGoBack()) router.back();
  else router.replace(ROUTES.accounts);
}

/** A new account, or one's names, place, and what it takes, with its status. */
export function useAccountFormScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const toOption = useRecordOption();
  const { can } = usePermissions();
  const form = useRecordForm({
    param: 'accountId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: accounts.useOne,
    send,
    // The roles show their accounts' names.
    refresh: [accounts.keys.all, accountRoleKeys],
    schema: createAccountSchema,
    empty: EMPTY_ACCOUNT,
    toValues: toAccountValues,
    toBody: toAccountBody,
    apiFields: Object.keys(EMPTY_ACCOUNT) as (keyof AccountValues)[],
    titles: {
      create: 'finance.accounts.new',
      update: 'finance.accounts.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: backToTree,
  });
  const { record } = form;
  const { control, setValue } = form.form;
  const [type, postable] = useWatch({ control, name: ['account_type', 'is_postable'] });
  const actions = useStatusActions({
    api: accountsApi,
    refresh: accounts.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE),
    deletable: true,
    onDeleted: backToTree,
  });
  const subtypes = type === '' ? [] : subtypesOf(type as AccountType);
  const none = { value: '', label: t('finance.accounts.noSubtype') };
  return {
    screen: { ...form.screen, actions },
    control,
    editing: form.editing,
    types: ACCOUNT_TYPES.map((value) => ({ value, label: t(`finance.types.${value}`) })),
    /** Another type has other subtypes, and other accounts above it. */
    typeChosen: () => {
      setValue('subtype', '');
      setValue('parent_id', null);
    },
    subtypes: [
      ...(postable || type === '' ? [] : [none]),
      ...subtypes.map((value) => ({ value, label: t(`finance.subtypes.${value}`) })),
    ],
    typed: type !== '',
    postable,
    // Only an account that takes no entries has others under it.
    parents: useMemo(
      () => accounts.source(toOption, { account_type: type, is_postable: false, status: 'active' }),
      [toOption, type],
    ),
    parentLabel: record?.parent ? name(record.parent.name_en, record.parent.name_ar) : null,
    currencies: [
      { value: '', label: t('finance.accounts.anyCurrency') },
      ...(useCurrencyOptions(form.screen.allowed) ?? []),
    ],
  };
}
