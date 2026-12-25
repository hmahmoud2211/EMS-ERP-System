import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { PurchaseOrderRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** Whom an order is from, what it comes to, and what its prices rest on. */
export function OrderCard({ order }: { order: PurchaseOrderRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { total, delivery_cost: delivery, committed } = order;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {order.title}
      </AppText>
      <LifecycleBadge status={order.status} />
      <DetailRow label={t('procurement.orders.fields.number')} value={order.number} ltr />
      <DetailRow
        label={t('procurement.orders.fields.supplier')}
        value={text.named(order.supplier)}
      />
      <DetailRow
        label={t('procurement.orders.fields.request')}
        value={order.purchase_request.number}
        ltr
      />
      {total && (
        <DetailRow label={t('procurement.quotations.fields.total')} value={text.money(total)} />
      )}
      {total && delivery && (
        <DetailRow
          label={t('procurement.compare.delivery')}
          value={text.amount(delivery, total.currency)}
        />
      )}
      {committed && (
        <DetailRow label={t('procurement.orders.fields.committed')} value={text.money(committed)} />
      )}
      <DetailRow
        label={t('procurement.orders.fields.basis')}
        value={t(`procurement.orders.basis.${order.price_basis}`)}
      />
      <DetailRow
        label={t('procurement.orders.fields.madeBy')}
        value={order.made_by?.display_name}
      />
      {order.approved_at && (
        <DetailRow
          label={t('procurement.orders.fields.approvedAt')}
          value={text.moment(order.approved_at)}
        />
      )}
      {order.sent_at && (
        <DetailRow
          label={t('procurement.orders.fields.sentAt')}
          value={text.moment(order.sent_at)}
        />
      )}
      {(order.cancel_reason ?? order.close_reason) && (
        <DetailRow
          label={t('procurement.orders.reason')}
          value={order.cancel_reason ?? order.close_reason}
        />
      )}
    </AppCard>
  );
}
