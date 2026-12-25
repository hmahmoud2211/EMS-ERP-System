import { router, useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import type { PurchaseOrderStatus } from '../api/orderingApi';
import { purchaseOrders, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** The order that a receipt or an invoice is for: the route names it, or it is chosen here among
 * those in `statuses`. */
export function useChosenOrder(permission: string, statuses: readonly PurchaseOrderStatus[]) {
  const text = useProcurementText();
  const { can } = usePermissions();
  const allowed = can(permission) && can(VIEW);
  const { purchaseOrderId = '' } = useLocalSearchParams<{ purchaseOrderId?: string }>();
  const query = purchaseOrders.useOne(purchaseOrderId, allowed);
  return {
    allowed,
    chosen: purchaseOrderId !== '',
    query,
    order: query.data,
    source: purchaseOrders.source(
      (order) => ({
        id: order.id,
        label: `${order.number} ${text.named(order.supplier)}`,
        description: order.title,
      }),
      { status: [...statuses] },
    ),
    choose: (id: string) => router.setParams({ purchaseOrderId: id }),
  };
}
