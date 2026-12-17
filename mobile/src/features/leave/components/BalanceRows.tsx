import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppCard, AppText, ListGroup, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';

import type { LeaveBalances } from '../api/leaveApi';
import { useBalanceText } from '../hooks/useBalanceText';
import { useLeaveText } from '../hooks/useLeaveText';

export interface BalanceRowsProps {
  account: LeaveBalances;
  /** Whose they are; null for one's own. */
  employeeId: string | null;
}

/** An employee's leave balances of the current leave year, each opening what it is made of. */
export function BalanceRows({ account, employeeId }: BalanceRowsProps) {
  const { t } = useTranslation();
  const text = useBalanceText();
  const { type } = useLeaveText();
  const open = (leaveTypeId: string) => () =>
    employeeId === null
      ? router.push({ pathname: ROUTES.ownLeaveBalance, params: { leaveTypeId } })
      : router.push({
          pathname: ROUTES.employeeLeaveBalance,
          params: { employeeId, leaveTypeId },
        });
  if (account.balances.length === 0) {
    return (
      <AppCard title={text.year(account)}>
        <AppText tone="secondary">{t('leave.balances.empty')}</AppText>
      </AppCard>
    );
  }
  return (
    <ListGroup title={text.year(account)}>
      {account.balances.map((balance) => (
        <ListItem
          key={balance.leave_type.id}
          title={type(balance.leave_type)}
          subtitle={text.remaining(balance)}
          meta={text.notes(balance) || undefined}
          onPress={balance.figures ? open(balance.leave_type.id) : undefined}
        />
      ))}
    </ListGroup>
  );
}
