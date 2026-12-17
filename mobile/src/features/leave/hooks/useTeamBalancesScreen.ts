import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useDepartmentFilter } from '@/features/organizations';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { LeaveBalances } from '../api/leaveApi';
import { balances } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

/** What is left of each type of leave, for everybody whose leave the user may see. */
export function useTeamBalancesScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const { can } = usePermissions();
  const allowed = can('leave.view');
  const search = useListSearch();
  const department = useDepartmentFilter();
  return {
    allowed,
    department,
    search,
    query: balances.useList(search.term, allowed, department.filters),
    filtered: search.filtered || department.filtered,
    onClearFilters: () => {
      search.clear();
      department.clear();
    },
    row: ({ employee, balances: each }: LeaveBalances) => ({
      title: text.employee(employee),
      subtitle:
        joinDetails(
          each.map(
            ({ leave_type: type, figures }) =>
              figures &&
              t('leave.balances.short', {
                type: text.type(type),
                days: format.days(figures.balance),
              }),
          ),
        ) || t('leave.balances.noneOfAny'),
      onPress: () =>
        router.push({
          pathname: ROUTES.employeeLeaveBalances,
          params: { employeeId: employee.id },
        }),
    }),
  };
}
