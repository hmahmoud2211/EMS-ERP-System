import { useTranslation } from 'react-i18next';

import { useReveal } from '@/hooks/useReveal';

import { profileApi } from '../api/profileApi';

/** The national ID, or a bank account's number by the account's id. */
type Revealed = { kind: 'nationalId' } | { kind: 'number'; accountId: string };

/** The numbers that an employee's profile keeps back, in full for whoever asks (`useReveal`). */
export function useProfileReveal(employeeId: string) {
  const { t } = useTranslation();
  const { show, sheet } = useReveal<Revealed>(
    (what) =>
      what.kind === 'nationalId'
        ? profileApi.nationalId(employeeId)
        : profileApi.accountNumber(employeeId, what.accountId),
    (what) => t(what?.kind === 'number' ? 'bank.number' : 'employees.personal.nationalId'),
  );
  return {
    nationalId: () => show({ kind: 'nationalId' }),
    number: (accountId: string) => show({ kind: 'number', accountId }),
    sheet,
  };
}
