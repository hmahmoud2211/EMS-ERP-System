import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';

import type {
  GoodsReceiptListItem,
  PurchaseReturnListItem,
  ReturnReason,
} from '../api/orderingApi';
import { useProcurementText } from './useProcurementText';

/** A goods receipt in a list: from whom, for which order, and when it came. */
export function useReceiptRow() {
  const text = useProcurementText();
  return (receipt: GoodsReceiptListItem) => ({
    title: text.named(receipt.supplier),
    subtitle: joinDetails([receipt.number, receipt.purchase_order.number, receipt.delivery_note]),
    meta: joinDetails([
      text.day(receipt.received_on),
      receipt.warehouse && text.named(receipt.warehouse),
    ]),
    onPress: () =>
      router.push({ pathname: ROUTES.goodsReceipt, params: { goodsReceiptId: receipt.id } }),
  });
}

/** What went back to a supplier, in a list: why, and when. */
export function useReturnRow() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const reason = (key: ReturnReason) => t(`procurement.returns.reasons.${key}`);
  return (back: PurchaseReturnListItem) => ({
    title: text.named(back.supplier),
    subtitle: joinDetails([back.number, back.purchase_order.number, reason(back.reason)]),
    meta: text.day(back.returned_on) ?? undefined,
    onPress: () =>
      router.push({ pathname: ROUTES.purchaseReturn, params: { purchaseReturnId: back.id } }),
  });
}
