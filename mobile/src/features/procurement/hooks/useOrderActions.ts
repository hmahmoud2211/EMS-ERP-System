import { type Href, router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem, AppIconName } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type PurchaseOrderRead, purchaseOrdersApi } from '../api/orderingApi';
import {
  ORDER_APPROVED,
  ORDER_OPEN,
  ORDER_WITH_SUPPLIER,
  PURCHASE_ORDER,
} from '../constants/procurement';
import { useOrderSteps } from './useOrderSteps';
import { AFTER_ORDER_CHANGE, MANAGE_INVOICES, RECEIVE } from './useProcurementQueries';
import { useSendForApproval } from './useSendForApproval';

/** What the user may do with an order besides its approval (D-169): change it, say that the
 * supplier has it, receive or bill it, open it for changes, close, cancel, or delete it. */
export function useOrderActions(order: PurchaseOrderRead | undefined) {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { sheets, send, ...steps } = useOrderSteps();
  const { status = 'draft', can_manage: manages = false, revision_no: revision = 1 } = order ?? {};
  const draft = manages && (status === 'draft' || status === 'returned');
  const approval = useSendForApproval({
    entity: PURCHASE_ORDER,
    record: order,
    sendable: draft,
    send: ({ id, ...body }, headers) => purchaseOrdersApi.act(id, 'submit', body, headers),
    refresh: AFTER_ORDER_CHANGE,
  });
  // One that was approved once is cancelled instead, so that it stays to be seen.
  const deletable = status === 'draft' && revision === 1;
  const removing = useDeleteAction({
    send: purchaseOrdersApi.remove,
    refresh: AFTER_ORDER_CHANGE,
    record: manages && deletable ? order : null,
    name: order?.number ?? '',
    message: t('procurement.orders.deleteMessage'),
    onDeleted: () => goBack(ROUTES.purchaseOrders),
  });
  if (!order) return { items: [], types: approval.types, sheets };
  const { id, version } = order;
  const item = (key: Action, icon: AppIconName, onPress: () => void): ActionItem => ({
    key,
    icon,
    label: t(`procurement.orders.actions.${key}`),
    destructive: key === 'close' || key === 'cancel',
    onPress,
  });
  const open = (to: Href) => () => router.push(to);
  const params = { purchaseOrderId: id };
  const step = (key: keyof typeof steps, icon: AppIconName) =>
    item(key, icon, () => steps[key].open({ id, version }));
  const edit = open({ pathname: ROUTES.editPurchaseOrder, params });
  const settled = ORDER_APPROVED.includes(status);
  const request = { purchaseRequestId: order.purchase_request.id };
  const may: [boolean, () => ActionItem][] = [
    [draft && order.can_view_prices, () => item('edit', 'pencil-outline', edit)],
    [
      manages && status === 'approved',
      () => item('send', 'send-outline', () => send({ id, version })),
    ],
    [
      can(RECEIVE) && ORDER_OPEN.includes(status),
      () =>
        item(
          'receive',
          'package-variant-closed',
          open({ pathname: ROUTES.newGoodsReceipt, params }),
        ),
    ],
    [
      can(MANAGE_INVOICES) && ORDER_WITH_SUPPLIER.includes(status),
      () =>
        item(
          'bill',
          'file-document-outline',
          open({ pathname: ROUTES.newSupplierInvoice, params }),
        ),
    ],
    [manages && settled && order.can_view_prices, () => item('details', 'truck-outline', edit)],
    [
      manages && ['approved', 'sent', 'rejected'].includes(status),
      () => step('revise', 'file-replace-outline'),
    ],
    [
      true,
      () =>
        item(
          'request',
          'cart-outline',
          open({ pathname: ROUTES.purchaseRequest, params: request }),
        ),
    ],
    [manages && status === 'partially_received', () => step('close', 'archive-outline')],
    [
      manages &&
        (['approved', 'sent', 'rejected'].includes(status) || (status === 'draft' && !deletable)),
      () => step('cancel', 'cancel'),
    ],
  ];
  const items = may.flatMap(([allowed, action]) => (allowed ? [action()] : []));
  return { items: [...approval.items, ...items, ...removing], types: approval.types, sheets };
}

type Action =
  'edit' | 'send' | 'receive' | 'bill' | 'details' | 'revise' | 'request' | 'close' | 'cancel';
