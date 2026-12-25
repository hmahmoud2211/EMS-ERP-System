import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';

import type { PurchaseReturnRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** To whom goods went back, why, and from which delivery. */
export function ReturnCard({ back }: { back: PurchaseReturnRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { goods_receipt: receipt, purchase_order: order, warehouse } = back;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {text.named(back.supplier)}
      </AppText>
      <DetailRow
        label={t('procurement.returns.fields.reason')}
        value={t(`procurement.returns.reasons.${back.reason}`)}
      />
      <DetailRow label={t('procurement.receipts.fields.number')} value={back.number} ltr />
      <DetailRow label={t('procurement.receipts.one')} value={receipt.number} ltr />
      <DetailRow label={t('procurement.receipts.fields.order')} value={order.number} ltr />
      <DetailRow
        label={t('procurement.returns.fields.returnedOn')}
        value={text.day(back.returned_on)}
      />
      {warehouse && (
        <DetailRow label={t('procurement.returns.fields.from')} value={text.named(warehouse)} />
      )}
      <DetailRow
        label={t('procurement.returns.fields.returnedBy')}
        value={back.returned_by?.display_name}
      />
      {back.note && <DetailRow label={t('procurement.receipts.fields.note')} value={back.note} />}
    </AppCard>
  );
}
