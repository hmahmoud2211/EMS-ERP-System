import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { useBalancesQuery, useOwnBalancesQuery } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

/** One employee's balances, and what HR may do about their leave. Nobody enters or adjusts their
 * own (PERMISSIONS §8). */
export function useEmployeeLeaveScreen() {
  const { t } = useTranslation();
  const text = useLeaveText();
  const { can } = usePermissions();
  const { employeeId = '' } = useLocalSearchParams<{ employeeId: string }>();
  const allowed = can('leave.view');
  const query = useBalancesQuery(employeeId, allowed && employeeId !== '');
  const own = useOwnBalancesQuery(allowed).data?.employee.id === employeeId;
  const account = query.data;
  const items: ActionItem[] = [];
  if (account && !own) {
    const params = { employeeId };
    if (can('leave.requests.manage')) {
      items.push({
        key: 'entry',
        label: t('leave.entries.new'),
        icon: 'calendar-plus',
        onPress: () => router.push({ pathname: ROUTES.newLeaveEntry, params }),
      });
    }
    if (can('leave.balances.adjust')) {
      items.push({
        key: 'adjust',
        label: t('leave.adjustments.new'),
        icon: 'plus-minus-variant',
        onPress: () => router.push({ pathname: ROUTES.newLeaveAdjustment, params }),
      });
    }
  }
  return {
    allowed,
    query,
    account,
    employeeId,
    title: account ? text.employee(account.employee) : t('leave.balances.one'),
    items,
  };
}
