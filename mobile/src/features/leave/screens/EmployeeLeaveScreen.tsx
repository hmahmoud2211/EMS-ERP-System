import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';

import { BalanceRows } from '../components/BalanceRows';
import { useEmployeeLeaveScreen } from '../hooks/useEmployeeLeaveScreen';

/** One employee's leave balances, with entering and adjusting for HR. */
export function EmployeeLeaveScreen() {
  const { t } = useTranslation();
  const { allowed, query, account, employeeId, title, items } = useEmployeeLeaveScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!account) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title}>
      <BalanceRows account={account} employeeId={employeeId} />
      <ActionList title={t('actions.title')} items={items} />
    </ScreenContainer>
  );
}
