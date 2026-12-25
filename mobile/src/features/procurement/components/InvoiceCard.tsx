import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { isZeroDecimal } from '@/utils/decimals';

import type { SupplierInvoiceRead } from '../api/invoicesApi';
import { useInvoiceText } from '../hooks/useInvoiceText';
import { useProcurementText } from '../hooks/useProcurementText';

/** Whose invoice it is, what it comes to, and who entered it and decided on it. */
export function InvoiceCard({ invoice }: { invoice: SupplierInvoiceRead }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { amount } = useInvoiceText(invoice);
  const { purchase_order: order, decided_by: decider, rounding } = invoice;
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {text.named(invoice.supplier)}
      </AppText>
      <LifecycleBadge status={invoice.status} />
      <DetailRow
        label={t('procurement.invoices.fields.supplierNo')}
        value={invoice.supplier_invoice_no}
        ltr
      />
      <DetailRow label={t('procurement.invoices.fields.number')} value={invoice.number} ltr />
      {order && <DetailRow label={t('procurement.orders.one')} value={order.number} ltr />}
      <DetailRow
        label={t('procurement.invoices.fields.invoiceDate')}
        value={text.day(invoice.invoice_date)}
      />
      <DetailRow
        label={t('procurement.invoices.fields.dueDate')}
        value={text.day(invoice.due_date)}
      />
      <DetailRow
        label={t('procurement.quotations.fields.total')}
        value={amount(invoice.lines_total)}
      />
      <DetailRow label={t('procurement.invoices.fields.tax')} value={amount(invoice.tax_total)} />
      {!isZeroDecimal(rounding) && (
        <DetailRow label={t('procurement.invoices.fields.rounding')} value={amount(rounding)} />
      )}
      <DetailRow label={t('procurement.invoices.fields.total')} value={text.money(invoice.total)} />
      <DetailRow
        label={t('procurement.invoices.fields.enteredBy')}
        value={invoice.entered_by?.display_name}
      />
      {decider && (
        <DetailRow label={t('procurement.suppliers.decidedBy')} value={decider.display_name} />
      )}
      {(invoice.cancel_reason ?? invoice.decision_note) && (
        <DetailRow
          label={t('procurement.orders.reason')}
          value={invoice.cancel_reason ?? invoice.decision_note}
        />
      )}
      {invoice.note && (
        <DetailRow label={t('procurement.receipts.fields.note')} value={invoice.note} />
      )}
    </AppCard>
  );
}
