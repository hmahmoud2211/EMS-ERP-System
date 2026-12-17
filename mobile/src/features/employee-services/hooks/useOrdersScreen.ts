import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ListFilters } from '@/api';
import { ROUTES } from '@/config/routes';
import { useDepartmentFilter } from '@/features/organizations';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { OrderItem } from '../api/servicesApi';
import { CLOSED, lookOf, PENDING } from '../utils/orders';
import { orders, VIEW } from './useServiceQueries';
import { useServiceText } from './useServiceText';

const VIEWS = ['waiting', 'mine', 'closed'] as const;
type OrderView = (typeof VIEWS)[number];

/** What the departments have to do for employees: those waiting the longest first, the user's own
 * among them, and those that are over, the latest first. */
export function useOrdersScreen() {
  const { t } = useTranslation();
  const text = useServiceText();
  const { can } = usePermissions();
  const me = useBootstrapQuery().data?.user.id ?? '';
  const [view, setView] = useState<OrderView>('waiting');
  const search = useListSearch();
  const department = useDepartmentFilter();
  const allowed = can(VIEW);
  const views: Record<OrderView, ListFilters> = {
    waiting: { status: PENDING },
    mine: { status: PENDING, assignee_user_id: me },
    closed: { status: CLOSED, sort: '-created_at' },
  };
  const row = (order: OrderItem) => {
    const status = lookOf(order.status);
    const title = text.service(order.service);
    const subtitle = joinDetails([order.number, order.requester?.display_name]);
    const meta = joinDetails([text.due(order), order.assignee?.display_name]) || undefined;
    return {
      title,
      subtitle,
      meta,
      status,
      accessibilityLabel: [title, subtitle, meta, text.status(order.status)]
        .filter(Boolean)
        .join(t('app.listSeparator')),
      onPress: () => router.push({ pathname: ROUTES.serviceOrder, params: { orderId: order.id } }),
    };
  };
  return {
    allowed,
    tabs: {
      tabs: VIEWS.map((value) => ({ value, label: t(`employeeServices.orders.${value}`) })),
      value: view,
      onChange: setView,
    },
    picker: department.picker,
    search,
    query: orders.useList(search.term, allowed, { ...views[view], ...department.filters }),
    filtered: search.filtered || department.filtered,
    onClearFilters: () => {
      search.clear();
      department.clear();
    },
    empty: t(`employeeServices.orders.none.${view}`),
    row,
  };
}
