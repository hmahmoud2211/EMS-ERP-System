import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow } from '@/components';

import type { SupplierQuotationRead } from '../api/purchasingApi';
import { useProcurementText } from '../hooks/useProcurementText';

/** Whose quotation it is, what it comes to, and its terms. */
export function QuotationCard({ quotation }: { quotation: SupplierQuotationRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { currency_code: currency } = quotation;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {text.named(quotation.supplier)}
      </AppText>
      <DetailRow
        label={t('procurement.quotations.fields.total')}
        value={text.money(quotation.total)}
      />
      <DetailRow
        label={t('procurement.quotations.fields.linesTotal')}
        value={text.amount(quotation.lines_total, currency)}
      />
      <DetailRow
        label={t('procurement.quotations.fields.delivery')}
        value={text.amount(quotation.delivery_cost, currency)}
      />
      <DetailRow
        label={t('procurement.quotations.fields.reference')}
        value={quotation.reference}
        ltr
      />
      <DetailRow
        label={t('procurement.quotations.fields.receivedOn')}
        value={text.day(quotation.received_on)}
      />
      <DetailRow
        label={t('procurement.quotations.fields.validUntil')}
        value={text.day(quotation.valid_until)}
      />
      <DetailRow
        label={t('procurement.suppliers.fields.within')}
        value={text.days(quotation.payment_terms_days)}
      />
      <DetailRow
        label={t('procurement.compare.leadTime')}
        value={text.days(quotation.lead_time_days)}
      />
      {quotation.notes && (
        <DetailRow label={t('procurement.quotations.fields.notes')} value={quotation.notes} />
      )}
    </AppCard>
  );
}
