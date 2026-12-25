import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';

import type { PurchaseOrderListItem } from '../api/orderingApi';
import { useProcurementText } from './useProcurementText';

/** A purchase order in a list: from whom, for how much, and when it is expected. */
export function useOrderRow() {
  const { t } = useTranslation();
  const text = useProcurementText();
  return (order: PurchaseOrderListItem) => {
    const expected = text.day(order.expected_on);
    return {
      title: order.title,
      subtitle: joinDetails([order.number, text.named(order.supplier)]),
      meta: joinDetails([
        order.total && text.money(order.total),
        expected && t('procurement.orders.expected', { date: expected }),
      ]),
      status: order.status,
      onPress: () =>
        router.push({ pathname: ROUTES.purchaseOrder, params: { purchaseOrderId: order.id } }),
    };
  };
}
