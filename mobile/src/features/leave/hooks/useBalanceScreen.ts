import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LedgerEntry } from '../api/leaveApi';
import { ledger, ownLedger, useBalancesQuery } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

/** One type's balance, and the entries it is the sum of: one's own, or of the employee that the
 * route names. */
export function useBalanceScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const { can, moduleOn } = usePermissions();
  const { employeeId = null, leaveTypeId = '' } = useLocalSearchParams<{
    employeeId?: string;
    leaveTypeId: string;
  }>();
  const allowed = employeeId === null ? moduleOn('leave') : can('leave.view');
  const { data: account } = useBalancesQuery(employeeId, allowed);
  const balance = account?.balances.find(({ leave_type: type }) => type.id === leaveTypeId);
  const own = ownLedger.useList('', allowed && employeeId === null, {
    leave_type_id: leaveTypeId,
  });
  const theirs = ledger.useList('', allowed && employeeId !== null, {
    leave_type_id: leaveTypeId,
    ...(employeeId !== null && { employee_id: employeeId }),
  });
  return {
    allowed,
    title: balance ? text.type(balance.leave_type) : t('leave.balances.one'),
    employee: employeeId !== null && account ? text.employee(account.employee) : null,
    account,
    balance,
    query: employeeId === null ? own : theirs,
    row: (entry: LedgerEntry) => {
      const request = entry.leave_request;
      return {
        title: t(`leave.ledger.${entry.kind}`),
        subtitle: joinDetails([
          format.calendarDate(entry.effective_on),
          request?.number,
          entry.reason,
        ]),
        value: format.days(entry.days, { signed: true }),
        onPress: request
          ? () =>
              router.push({
                pathname: ROUTES.leaveRequest,
                params: { leaveRequestId: request.id },
              })
          : undefined,
      };
    },
  };
}
