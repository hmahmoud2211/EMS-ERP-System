import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';

import type { LeaveBalance } from '../api/leaveApi';
import { useOwnBalancesQuery } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

// Beside the first one, which has the figure.
const OTHERS = 2;

/** How much of it is left, of what there was to take; only for drawing. */
function shareLeft({ figures }: LeaveBalance): number {
  const left = Math.max(Number(figures?.balance ?? 0), 0);
  const used = Math.max(Number(figures?.used ?? 0), 0);
  return left + used === 0 ? 0 : left / (left + used);
}

/** What is left of the user's own leave: the first type in full, and the next ones in a line. */
export function useLeaveWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { type } = useLeaveText();
  const query = useOwnBalancesQuery(true);
  const counted = (query.data?.balances ?? []).filter(({ figures }) => figures !== null);
  const [first, ...rest] = counted;
  const days = ({ figures }: LeaveBalance) => format.days(figures?.balance ?? '0');
  return {
    query,
    value: first ? days(first) : t('dashboard.noValue'),
    detail: first
      ? t('leave.widgets.left', { type: type(first.leave_type) })
      : t('leave.balances.empty'),
    share: first ? shareLeft(first) : null,
    others: rest
      .slice(0, OTHERS)
      .map((balance) =>
        t('leave.balances.short', { type: type(balance.leave_type), days: days(balance) }),
      ),
    open: () => router.push(ROUTES.leave),
  };
}
