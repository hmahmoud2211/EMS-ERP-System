import { useMutation } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { AppState } from 'react-native';

import { apiErrorMessage } from '@/api';
import { useToast } from '@/components';
import { useConfirm } from '@/hooks/useConfirm';
import { isStepUpCancelled, useStepUp } from '@/hooks/useStepUp';

import { profileApi } from '../api/profileApi';

/** The national ID, or a bank account's number by the account's id. */
type Revealed = { kind: 'nationalId' } | { kind: 'number'; accountId: string };

/**
 * A number the profile keeps back (SECURITY §7), shown in full when somebody asks and confirms,
 * as the API records each time. It is never cached: closing the sheet, or leaving the app, as its
 * switcher keeps a picture of the screen, forgets it.
 */
export function useReveal(employeeId: string) {
  const { t } = useTranslation();
  const toast = useToast();
  const confirm = useConfirm();
  const stepUp = useStepUp();
  const { mutate, data, variables, reset } = useMutation({
    mutationFn: (what: Revealed) =>
      stepUp.run(() =>
        what.kind === 'nationalId'
          ? profileApi.nationalId(employeeId)
          : profileApi.accountNumber(employeeId, what.accountId),
      ),
    gcTime: 0,
    onError: (error) => {
      if (!isStepUpCancelled(error)) toast(apiErrorMessage(error, t));
    },
  });
  useEffect(() => {
    const subscription = AppState.addEventListener('change', (state) => {
      if (state !== 'active') reset();
    });
    return () => subscription.remove();
  }, [reset]);
  const ask = async (what: Revealed) => {
    const confirmed = await confirm({
      title: t('employees.reveal.title'),
      message: t('employees.reveal.message'),
      confirmLabel: t('employees.reveal.confirm'),
    });
    if (confirmed) mutate(what);
  };
  return {
    nationalId: () => void ask({ kind: 'nationalId' }),
    number: (accountId: string) => void ask({ kind: 'number', accountId }),
    sheet: {
      title: t(
        variables?.kind === 'number' ? 'employees.bank.number' : 'employees.personal.nationalId',
      ),
      value: data ?? null,
      onClose: reset,
    },
  };
}
