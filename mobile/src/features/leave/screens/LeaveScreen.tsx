import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  AppCard,
  EmptyState,
  HubSections,
  QueryState,
  ScreenContainer,
} from '@/components';

import { BalanceRows } from '../components/BalanceRows';
import { useLeaveScreen } from '../hooks/useLeaveScreen';

/** One's own leave balances, asking for leave, and the way to everything else in the module. */
export function LeaveScreen() {
  const { t } = useTranslation();
  const title = t('modules.leave.title');
  const { allowed, employee, balances, ask, sections } = useLeaveScreen();
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!employee && sections.length === 0) {
    return (
      <ScreenContainer title={title}>
        <EmptyState
          title={t('leave.noEmployee')}
          message={t('leave.noEmployeeMessage')}
          icon="beach"
        />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      scroll
      title={title}
      footer={
        ask && (
          <ActionBar>
            <AppButton label={t('leave.requests.new')} icon="beach" onPress={ask} />
          </ActionBar>
        )
      }
    >
      {employee &&
        (balances.data ? (
          <BalanceRows account={balances.data} employeeId={null} />
        ) : (
          <AppCard>
            <QueryState query={balances} />
          </AppCard>
        ))}
      <HubSections sections={sections} />
    </ScreenContainer>
  );
}
