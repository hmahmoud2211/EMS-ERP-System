import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type PurchaseRequestRead, purchaseRequestsApi } from '../api/purchasingApi';
import { PURCHASE_REQUEST } from '../constants/procurement';
import { AFTER_REQUEST_CHANGE, MANAGE_RFQS, ORDER } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';
import { useSendForApproval } from './useSendForApproval';

/** What the user may do with a purchase request besides its approval (D-167): change it, send it
 * for approval, once it is approved ask suppliers for quotations or order it, cancel it, or delete
 * a draft. */
export function usePurchaseRequestActions(request: PurchaseRequestRead | undefined) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const cancel = useReasonSheet<{ id: string; version: number }>({
    send: ({ id, version }, reason, headers) =>
      purchaseRequestsApi.act(id, 'cancel', { version, reason }, headers),
    refresh: AFTER_REQUEST_CHANGE,
    title: t('procurement.requests.cancelTitle'),
    message: t('procurement.requests.cancelMessage'),
    label: t('procurement.requests.cancelReason'),
    confirmLabel: t('procurement.requests.actions.cancel'),
    done: t('procurement.requests.cancelDone'),
    destructive: true,
    required: true,
  });
  const { status = 'draft', can_manage: manages = false } = request ?? {};
  const changes = manages && (status === 'draft' || status === 'returned');
  const approval = useSendForApproval({
    entity: PURCHASE_REQUEST,
    record: request,
    sendable: changes,
    send: ({ id, ...body }, headers) => purchaseRequestsApi.act(id, 'submit', body, headers),
    refresh: AFTER_REQUEST_CHANGE,
  });
  const removing = useDeleteAction({
    send: purchaseRequestsApi.remove,
    refresh: AFTER_REQUEST_CHANGE,
    record: changes && status === 'draft' ? request : null,
    name: request?.number ?? '',
    message: t('procurement.requests.deleteMessage'),
    onDeleted: () => goBack(ROUTES.purchaseRequests),
  });
  if (!request) return { items: [], types: approval.types, cancel: cancel.sheet };
  const { id, version } = request;
  const items: ActionItem[] = [];
  if (changes) {
    items.push({
      key: 'edit',
      label: t('procurement.requests.actions.edit'),
      icon: 'pencil-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.editPurchaseRequest, params: { purchaseRequestId: id } }),
    });
  }
  items.push(...approval.items);
  if (status === 'approved' && can(MANAGE_RFQS)) {
    items.push({
      key: 'ask',
      label: t('procurement.requests.actions.askQuotations'),
      icon: 'email-outline',
      onPress: () => router.push({ pathname: ROUTES.newRfq, params: { purchaseRequestId: id } }),
    });
  }
  if (status === 'approved' && can(ORDER)) {
    items.push({
      key: 'order',
      label: t('procurement.requests.actions.order'),
      icon: 'clipboard-list-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.newPurchaseOrder, params: { purchaseRequestId: id } }),
    });
  }
  if (status === 'approved' && manages) {
    items.push({
      key: 'cancel',
      label: t('procurement.requests.actions.cancel'),
      icon: 'cancel',
      destructive: true,
      onPress: () => cancel.open({ id, version }),
    });
  }
  return { items: [...items, ...removing], types: approval.types, cancel: cancel.sheet };
}
