import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardWidget, DetailRow } from '@/components';
import { ROUTES } from '@/config/routes';

import { useBalanceText } from '../hooks/useBalanceText';
import { useOwnBalancesQuery } from '../hooks/useLeaveQueries';
import { useLeaveText } from '../hooks/useLeaveText';

/** On Home: what is left of the user's own leave. */
export function LeaveWidget() {
  const { t } = useTranslation();
  const text = useBalanceText();
  const { type } = useLeaveText();
  const query = useOwnBalancesQuery(true);
  const counted = (query.data?.balances ?? []).filter(({ figures }) => figures !== null);
  return (
    <DashboardWidget
      title={t('leave.widgets.mine')}
      icon="beach"
      onPress={() => router.push(ROUTES.leave)}
      query={query}
    >
      {counted.length === 0 && <AppText tone="secondary">{t('leave.balances.empty')}</AppText>}
      {counted.map((balance) => (
        <DetailRow
          key={balance.leave_type.id}
          label={type(balance.leave_type)}
          value={text.remaining(balance)}
        />
      ))}
    </DashboardWidget>
  );
}
