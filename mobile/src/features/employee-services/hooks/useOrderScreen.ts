import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import { useOrderActions } from './useOrderActions';
import { orders, VIEW } from './useServiceQueries';

/** One thing that a department does for an employee, with what they asked for. */
export function useOrderScreen() {
  const { can } = usePermissions();
  const { orderId = '' } = useLocalSearchParams<{ orderId: string }>();
  const allowed = can(VIEW);
  const query = orders.useOne(orderId, allowed);
  return { allowed, query, order: query.data, actions: useOrderActions(query.data) };
}
