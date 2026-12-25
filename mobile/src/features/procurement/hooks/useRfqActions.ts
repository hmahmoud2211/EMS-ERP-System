import { type Href, router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';

import { type RfqRead, rfqsApi } from '../api/purchasingApi';
import { RFQ_OPEN } from '../constants/procurement';
import { useOrderSelected } from './useOrderSelected';
import { AFTER_RFQ_CHANGE } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

interface Sent {
  id: string;
  version: number;
}

/** What the user may do with a request for quotation (D-168): change it, mark it as sent, compare
 * what the suppliers answered, cancel it, or delete a draft. */
export function useRfqActions(rfq: RfqRead | undefined) {
  const { t } = useTranslation();
  const { run } = useRecordAction(
    ({ id, version }: Sent, headers) => rfqsApi.act(id, 'send', { version }, headers),
    AFTER_RFQ_CHANGE,
  );
  const order = useOrderSelected(rfq);
  const cancel = useReasonSheet<Sent>({
    send: ({ id, version }, reason, headers) =>
      rfqsApi.act(id, 'cancel', { version, reason }, headers),
    refresh: AFTER_RFQ_CHANGE,
    title: t('procurement.rfqs.cancelTitle'),
    message: t('procurement.rfqs.cancelMessage'),
    label: t('procurement.rfqs.cancelReason'),
    confirmLabel: t('procurement.rfqs.actions.cancel'),
    done: t('procurement.rfqs.cancelDone'),
    destructive: true,
    required: true,
  });
  const { status = 'draft', can_manage: manages = false } = rfq ?? {};
  const removing = useDeleteAction({
    send: rfqsApi.remove,
    refresh: AFTER_RFQ_CHANGE,
    record: manages && status === 'draft' ? rfq : null,
    name: rfq?.number ?? '',
    message: t('procurement.rfqs.deleteMessage'),
    onDeleted: () => goBack(ROUTES.rfqs),
  });
  if (!rfq) return { items: [], cancel: cancel.sheet };
  const { id, version } = rfq;
  const open = (to: Href) => () => router.push(to);
  const params = { rfqId: id };
  const items: ActionItem[] = [];
  if (rfq.can_view_prices && rfq.quotation_count > 0) {
    items.push({
      key: 'compare',
      label: t('procurement.rfqs.actions.compare'),
      icon: 'compare-horizontal',
      onPress: open({ pathname: ROUTES.compareQuotations, params }),
    });
  }
  items.push(...order);
  if (manages && status === 'draft') {
    items.push({
      key: 'send',
      label: t('procurement.rfqs.actions.send'),
      icon: 'send-outline',
      onPress: () =>
        void run({
          send: { id, version },
          confirm: {
            title: t('procurement.rfqs.sendTitle'),
            message: t('procurement.rfqs.sendMessage'),
            confirmLabel: t('procurement.rfqs.actions.send'),
          },
          done: t('procurement.rfqs.sendDone'),
        }),
    });
  }
  if (manages && RFQ_OPEN.includes(status)) {
    items.push({
      key: 'edit',
      label: t(`procurement.rfqs.actions.${status === 'draft' ? 'edit' : 'day'}`),
      icon: 'pencil-outline',
      onPress: open({ pathname: ROUTES.editRfq, params }),
    });
  }
  items.push({
    key: 'request',
    label: t('procurement.rfqs.actions.request'),
    icon: 'cart-outline',
    onPress: open({
      pathname: ROUTES.purchaseRequest,
      params: { purchaseRequestId: rfq.purchase_request.id },
    }),
  });
  // A draft is deleted instead.
  if (manages && status === 'sent') {
    items.push({
      key: 'cancel',
      label: t('procurement.rfqs.actions.cancel'),
      icon: 'cancel',
      destructive: true,
      onPress: () => cancel.open({ id, version }),
    });
  }
  return { items: [...items, ...removing], cancel: cancel.sheet };
}
