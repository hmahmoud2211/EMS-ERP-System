import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useSentRecord } from '@/features/approvals';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';
import { isZeroDecimal } from '@/utils/decimals';

import { type PurchaseOrderLineRead, purchaseOrdersApi } from '../api/orderingApi';
import { ORDER_WITH_SUPPLIER } from '../constants/procurement';
import { useInvoiceRow } from './useInvoiceRow';
import { useOrderActions } from './useOrderActions';
import {
  AFTER_ORDER_CHANGE,
  goodsReceipts,
  purchaseOrders,
  SEE_INVOICES,
  supplierInvoices,
  VIEW,
} from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useReceiptRow } from './useReceiptRow';

/** One order: what is asked of the supplier, who decides, what came, and what was billed. The API
 * shows it to whoever is asked to approve it too, so the page needs no grant of its own. */
export function usePurchaseOrderScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can, moduleOn } = usePermissions();
  const { purchaseOrderId = '' } = useLocalSearchParams<{ purchaseOrderId: string }>();
  const allowed = moduleOn('procurement');
  const query = purchaseOrders.useOne(purchaseOrderId, allowed);
  const order = query.data;
  const outcome = useSentRecord({
    record: order,
    withdraw: ({ id, ...body }, headers) => purchaseOrdersApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_ORDER_CHANGE,
    changer: order?.can_manage,
  });
  const { items, types, sheets } = useOrderActions(order);
  const sent = order !== undefined && ORDER_WITH_SUPPLIER.includes(order.status);
  const of = { purchase_order_id: purchaseOrderId };
  const some = (quantity: string, key: 'came' | 'billed', line: PurchaseOrderLineRead) =>
    !isZeroDecimal(quantity) &&
    t(`procurement.orders.${key}`, { quantity: text.quantity(quantity, line.unit) });
  return {
    allowed,
    query,
    order,
    line: (line: PurchaseOrderLineRead) => ({
      title: text.what(line),
      subtitle: joinDetails([
        line.unit_price &&
          t('procurement.requests.line.each', {
            price: text.amount(line.unit_price, order?.total?.currency ?? ''),
          }),
        text.day(line.expected_on),
        line.note,
      ]),
      meta: joinDetails([
        some(line.received_quantity, 'came', line),
        some(line.billed_quantity, 'billed', line),
      ]),
      value: text.quantity(line.quantity, line.unit),
    }),
    receipts: {
      shown: sent && can(VIEW),
      query: goodsReceipts.useList('', sent && can(VIEW), of),
      row: useReceiptRow(),
    },
    invoices: {
      shown: sent && can(SEE_INVOICES),
      query: supplierInvoices.useList('', sent && can(SEE_INVOICES), of),
      row: useInvoiceRow(),
    },
    outcome: { ...outcome, more: items },
    types,
    sheets,
  };
}
