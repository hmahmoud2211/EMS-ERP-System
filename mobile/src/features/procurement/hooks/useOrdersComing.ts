import { useQuery } from '@tanstack/react-query';

import { joinDetails, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { fetchCommitments } from '../api/orderingApi';
import { ORDER_OPEN } from '../constants/procurement';
import { purchaseOrders, SEE_PRICES } from './useProcurementQueries';

const COMING = { status: ORDER_OPEN };

/** How many orders suppliers are still to deliver, and for whoever sees prices, what approved
 * orders commit to and isn't received yet, one sum for each currency. The API counts. */
export function useOrdersComing() {
  const format = useFormatters();
  const { can } = usePermissions();
  const query = purchaseOrders.useCount(true, COMING);
  const committed = useQuery({
    // It changes with the orders.
    queryKey: [...purchaseOrders.keys.lists(), 'commitments'],
    queryFn: ({ signal }) => fetchCommitments(signal),
    enabled: can(SEE_PRICES),
  });
  const sums = committed.data?.items ?? [];
  return {
    query,
    count: format.number(query.data ?? 0),
    amount: joinDetails(sums.map(({ amount, currency }) => format.money(amount, currency))),
  };
}
