import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { joinDetails, useFormatters } from '@/localization';
import { isZeroDecimal } from '@/utils/decimals';

import type { LeaveBalance, LeaveBalances } from '../api/leaveApi';

/** The words for a balance: what is left of it, what waits for a decision, and what lapses. */
export function useBalanceText() {
  const { t } = useTranslation();
  const format = useFormatters();
  return useMemo(() => {
    const expiring = ({ figures }: LeaveBalance): string | null =>
      figures?.expiring
        ? t('leave.balances.expiring', {
            days: format.days(figures.expiring.days),
            date: format.calendarDate(figures.expiring.on),
          })
        : null;
    return {
      expiring,
      year: ({ year }: Pick<LeaveBalances, 'year'>): string =>
        t('leave.balances.year', {
          start: format.calendarDate(year.starts_on),
          end: format.calendarDate(year.ends_on),
        }),
      remaining: ({ figures }: LeaveBalance): string =>
        figures
          ? t('leave.balances.left', { days: format.days(figures.balance) })
          : t('leave.balances.none'),
      notes: (balance: LeaveBalance): string =>
        joinDetails([
          balance.figures &&
            !isZeroDecimal(balance.figures.pending) &&
            t('leave.balances.pending', { days: format.days(balance.figures.pending) }),
          expiring(balance),
          balance.terms === null && t('leave.balances.closed'),
        ]),
    };
  }, [t, format]);
}
