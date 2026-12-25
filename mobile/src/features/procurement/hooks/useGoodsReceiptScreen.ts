import { type Href, router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { GoodsReceiptLineRead, QualityInspectionRead } from '../api/orderingApi';
import { hasLeft } from '../utils/sendingBackValues';
import { goodsReceipts, INSPECT, purchaseReturns, RECEIVE, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useReceiptLineText } from './useReceiptLineText';
import { useReturnRow } from './useReceiptRow';

/** One delivery: what came, what was found when it was inspected, and what went back (D-170). */
export function useGoodsReceiptScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const lineText = useReceiptLineText();
  const { can } = usePermissions();
  const { goodsReceiptId = '' } = useLocalSearchParams<{ goodsReceiptId: string }>();
  const allowed = can(VIEW);
  const query = goodsReceipts.useOne(goodsReceiptId, allowed);
  const receipt = query.data;
  const items: ActionItem[] = [];
  if (receipt) {
    const open = (to: Href) => () => router.push(to);
    const params = { goodsReceiptId };
    if (can(INSPECT) && hasLeft(receipt, 'inspection')) {
      items.push({
        key: 'inspect',
        label: t('procurement.receipts.actions.inspect'),
        icon: 'clipboard-check-outline',
        onPress: open({ pathname: ROUTES.inspectGoods, params }),
      });
    }
    if (can(RECEIVE) && hasLeft(receipt, 'return')) {
      items.push({
        key: 'return',
        label: t('procurement.receipts.actions.return'),
        icon: 'undo-variant',
        onPress: open({ pathname: ROUTES.returnGoods, params }),
      });
    }
    items.push({
      key: 'order',
      label: t('procurement.receipts.actions.order'),
      icon: 'clipboard-list-outline',
      onPress: open({
        pathname: ROUTES.purchaseOrder,
        params: { purchaseOrderId: receipt.purchase_order.id },
      }),
    });
  }
  const names = new Map(receipt?.lines.map((line) => [line.id, lineText.name(line)]));
  return {
    allowed,
    query,
    receipt,
    items,
    changes: can(RECEIVE) || can(INSPECT),
    line: (line: GoodsReceiptLineRead) => ({
      ...lineText.row(line),
      meta: lineText.outcome(line),
    }),
    /** Who looked at it, and what they found wrong. */
    inspection: (inspection: QualityInspectionRead) => ({
      title: text.day(inspection.inspected_on) ?? '',
      subtitle:
        inspection.lines
          .filter(({ finding }) => finding)
          .map((line) =>
            t('procurement.receipts.found', {
              what: names.get(line.receipt_line_id) ?? '',
              finding: line.finding,
            }),
          )
          .join('\n') || t('procurement.receipts.allGood'),
      meta: joinDetails([inspection.inspected_by?.display_name, inspection.note]),
    }),
    returns: {
      query: purchaseReturns.useList('', allowed, { goods_receipt_id: goodsReceiptId }),
      row: useReturnRow(),
    },
  };
}
