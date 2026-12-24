import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { ActionItem, SheetChoice } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRequestTypeChoice } from '@/features/approvals';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type PurchaseRequestRead, purchaseRequestsApi } from '../api/purchasingApi';
import { PURCHASE_REQUEST } from '../constants/procurement';
import { AFTER_REQUEST_CHANGE, MANAGE_RFQS } from './useProcurementQueries';
import { useReasonSheet } from './useReasonSheet';

interface Submit {
  id: string;
  version: number;
  request_type_id: string | null;
}

/** What the user may do with a purchase request besides its approval (D-167): change it, send it
 * for approval, ask suppliers for quotations once it is approved, cancel it, or delete a draft. */
export function usePurchaseRequestActions(request: PurchaseRequestRead | undefined) {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const [choosing, setChoosing] = useState(false);
  const { run } = useRecordAction(
    ({ id, ...body }: Submit, headers) => purchaseRequestsApi.act(id, 'submit', body, headers),
    AFTER_REQUEST_CHANGE,
  );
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
  // Without approvals there is nobody to send it to.
  const sendable = changes && moduleOn('approvals');
  // A returned one keeps its request type.
  const types = useRequestTypeChoice(PURCHASE_REQUEST, sendable && status === 'draft').options;
  const removing = useDeleteAction({
    send: purchaseRequestsApi.remove,
    refresh: AFTER_REQUEST_CHANGE,
    record: changes && status === 'draft' ? request : null,
    name: request?.number ?? '',
    message: t('procurement.requests.deleteMessage'),
    onDeleted: () => goBack(ROUTES.purchaseRequests),
  });
  if (!request) return { items: [], types: null, cancel: cancel.sheet };
  const { id, version } = request;
  const submit = (requestTypeId: string | null) => {
    setChoosing(false);
    void run({
      send: { id, version, request_type_id: requestTypeId },
      done: t('approvals.records.sent'),
    });
  };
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
  if (sendable) {
    items.push({
      key: 'submit',
      label: t('approvals.records.send'),
      icon: 'send-check-outline',
      onPress: () => (types.length > 0 ? setChoosing(true) : submit(null)),
    });
  }
  if (status === 'approved' && can(MANAGE_RFQS)) {
    items.push({
      key: 'ask',
      label: t('procurement.requests.actions.askQuotations'),
      icon: 'email-outline',
      onPress: () => router.push({ pathname: ROUTES.newRfq, params: { purchaseRequestId: id } }),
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
  return {
    items: [...items, ...removing],
    cancel: cancel.sheet,
    types: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('approvals.records.type'),
      choices: types.map(({ value, label }): SheetChoice<string> => ({ key: value, title: label })),
      onChoose: submit,
    },
  };
}
