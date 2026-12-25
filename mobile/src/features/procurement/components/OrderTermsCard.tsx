import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';

import type { PurchaseOrderRead } from '../api/orderingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** Where an order goes, how it comes, and how it is paid: what is known of it. */
export function OrderTermsCard({ order }: { order: PurchaseOrderRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { contact, warehouse } = order;
  const rows: [string, string | null | undefined][] = [
    [t('procurement.orders.fields.warehouse'), warehouse && text.named(warehouse)],
    [t('procurement.orders.fields.address'), order.delivery_address],
    [t('procurement.orders.fields.deliveryTerms'), order.delivery_terms],
    [t('procurement.orders.fields.contact'), contact?.name],
    [t('procurement.orders.fields.shipping'), order.shipping_method],
    [t('procurement.orders.fields.tracking'), order.tracking_reference],
    [t('procurement.suppliers.fields.within'), text.days(order.payment_terms_days)],
    [t('procurement.suppliers.fields.paymentNote'), order.payment_terms_note],
    [t('procurement.orders.fields.notes'), order.notes],
  ];
  return (
    <AppCard title={t('procurement.orders.terms')}>
      <DetailRow
        label={t('procurement.orders.fields.expectedOn')}
        value={text.day(order.expected_on)}
      />
      {rows.map(([label, value]) =>
        value ? <DetailRow key={label} label={label} value={value} /> : null,
      )}
    </AppCard>
  );
}
