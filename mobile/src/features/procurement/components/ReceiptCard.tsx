import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';

import type { GoodsReceiptRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** From whom a delivery came, for which order, where to, and who received it. */
export function ReceiptCard({ receipt }: { receipt: GoodsReceiptRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { purchase_order: order, warehouse } = receipt;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {text.named(receipt.supplier)}
      </AppText>
      <DetailRow label={t('procurement.receipts.fields.number')} value={receipt.number} ltr />
      <DetailRow label={t('procurement.receipts.fields.order')} value={order.number} ltr />
      <DetailRow
        label={t('procurement.receipts.fields.receivedOn')}
        value={text.day(receipt.received_on)}
      />
      {warehouse && (
        <DetailRow label={t('inventory.warehouses.one')} value={text.named(warehouse)} />
      )}
      <DetailRow
        label={t('procurement.receipts.fields.deliveryNote')}
        value={receipt.delivery_note}
        ltr
      />
      <DetailRow
        label={t('procurement.receipts.fields.receivedBy')}
        value={receipt.received_by?.display_name}
      />
      {receipt.note && (
        <DetailRow label={t('procurement.receipts.fields.note')} value={receipt.note} />
      )}
    </AppCard>
  );
}
