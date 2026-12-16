import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { useRecordAction } from '@/hooks/useRecordAction';

import { type BankAccountCreate, bankAccountsApi } from '../api/profileApi';
import { createBankAccountSchema } from '../schemas/personalSchemas';
import {
  EMPTY_BANK_ACCOUNT,
  toBankAccountBody,
  toBankAccountValues,
} from '../utils/personalValues';
import { useEmployeeTab } from './useEmployeeTab';
import { usePartForm } from './usePartForm';
import { afterProfileChange, bankAccountsQuery } from './useProfileQueries';

/** An employee's bank account (`employees.bank_accounts.manage`): its number is given once, and
 * one account is the primary, which the pay goes to. */
export function useBankAccountFormScreen() {
  const { t } = useTranslation();
  const { employeeId, back } = useEmployeeTab('personal');
  const api = bankAccountsApi(employeeId);
  const refresh = afterProfileChange(employeeId);
  const { control, record, editing, screen } = usePartForm({
    param: 'bankAccountId',
    permission: 'employees.bank_accounts.manage',
    query: bankAccountsQuery(employeeId),
    parts: (accounts) => accounts,
    send: {
      create: api.create,
      update: (
        id,
        { number: _number, number_type: _type, ...body }: BankAccountCreate & { version: number },
      ) => api.update(id, body),
    },
    remove: api.remove,
    refresh,
    schema: createBankAccountSchema,
    empty: EMPTY_BANK_ACCOUNT,
    toValues: toBankAccountValues,
    toBody: toBankAccountBody,
    titles: { create: 'employees.bank.new', update: 'employees.bank.edit' },
    nameOf: (account) => account.bank_name,
    deleteMessage: 'employees.bank.deleteMessage',
    back,
  });
  const primary = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      api.act(id, 'make-primary', { version }, headers),
    refresh,
  );
  const makePrimary = async (id: string, version: number, name: string) =>
    primary.run({
      send: { id, version },
      confirm: {
        title: t('employees.bank.primaryTitle'),
        message: t('employees.bank.primaryMessage', { name }),
        confirmLabel: t('employees.bank.makePrimary'),
      },
      done: t('employees.bank.primaryDone'),
    });
  const actions: ActionItem[] = [...screen.actions];
  if (record && !record.is_primary) {
    actions.unshift({
      key: 'primary',
      label: t('employees.bank.makePrimary'),
      icon: 'check-circle-outline',
      onPress: () => void makePrimary(record.id, record.version, record.bank_name),
    });
  }
  return { screen: { ...screen, actions }, control, editing };
}
