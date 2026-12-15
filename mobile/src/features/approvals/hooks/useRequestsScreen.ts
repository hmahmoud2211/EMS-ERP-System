import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { AppTab } from '@/components';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { usePendingApprovalsQuery } from './useApprovalQueries';

export type RequestsView = 'mine' | 'inbox' | 'all';

/** The Requests tab (SCREEN_INVENTORY §2): one's own requests, the decisions that wait for one,
 * and every approval for whoever oversees them. Only the views the user may open show. */
export function useRequestsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const decides = can('approvals.tasks.act');
  const pending = usePendingApprovalsQuery(decides).data ?? 0;
  const tabs: AppTab<RequestsView>[] = [];
  if (can('approvals.requests.create')) tabs.push({ value: 'mine', label: t('approvals.mine') });
  if (decides) {
    const badge = pending > 0 ? format.number(pending) : undefined;
    tabs.push({ value: 'inbox', label: t('approvals.inbox'), badge });
  }
  if (can('approvals.requests.view')) tabs.push({ value: 'all', label: t('approvals.all') });
  const [chosen, setChosen] = useState<RequestsView | null>(null);
  const view = tabs.find((tab) => tab.value === chosen)?.value ?? tabs[0]?.value ?? null;
  return { tabs, view, setView: setChosen };
}
