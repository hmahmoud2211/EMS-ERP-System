import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { usePermissions } from '@/permissions';

import { purchaseOrdersApi } from '../api/orderingApi';
import type { RfqRead } from '../api/purchasingApi';
import { AFTER_ORDER_CHANGE, ORDER } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** Ordering what the selected supplier quoted (D-169): a draft with its prices and its terms, of
 * all that isn't ordered yet, which then opens to be changed or sent for approval. */
export function useOrderSelected(rfq: RfqRead | undefined): ActionItem[] {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can } = usePermissions();
  const { run } = useRecordAction(async ({ rfqId }: { rfqId: string }, headers) => {
    const order = await purchaseOrdersApi.create({ rfq_id: rfqId }, headers);
    router.push({ pathname: ROUTES.purchaseOrder, params: { purchaseOrderId: order.id } });
  }, AFTER_ORDER_CHANGE);
  if (rfq?.status !== 'closed' || !rfq.selection || !can(ORDER)) return [];
  const { id, selection } = rfq;
  return [
    {
      key: 'order',
      label: t('procurement.rfqs.actions.order'),
      icon: 'clipboard-list-outline',
      onPress: () =>
        void run({
          send: { rfqId: id },
          confirm: {
            title: t('procurement.orders.fromQuotation.title', {
              name: text.named(selection.supplier),
            }),
            message: t('procurement.orders.fromQuotation.message'),
            confirmLabel: t('procurement.orders.fromQuotation.confirm'),
          },
          done: t('procurement.orders.fromQuotation.done'),
        }),
    },
  ];
}
