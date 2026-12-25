import { useTranslation } from 'react-i18next';

import { FormDateField, FormSection, FormTextField } from '@/components';

import type { InvoiceFormState } from '../hooks/useInvoiceForm';

/** What stands at the top of the paper. */
export function InvoicePaperFields({
  control,
  today,
  ofOrder,
}: Pick<InvoiceFormState, 'control' | 'today' | 'ofOrder'>) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name="supplier_invoice_no"
        label={t('procurement.invoices.fields.supplierNo')}
        helper={t('procurement.invoices.fields.supplierNoHelper')}
        autoCapitalize="characters"
        required
        ltr
      />
      <FormDateField
        control={control}
        name="invoice_date"
        label={t('procurement.invoices.fields.invoiceDate')}
        maximumDate={today}
        required
      />
      <FormDateField
        control={control}
        name="due_date"
        label={t('procurement.invoices.fields.dueDate')}
        helper={ofOrder ? t('procurement.invoices.fields.dueDateHelper') : undefined}
        clearable
      />
    </>
  );
}

/** What stands at its end. The total is typed as it is there, so that a wrong line shows. */
export function InvoiceTotalFields({ control }: Pick<InvoiceFormState, 'control'>) {
  const { t } = useTranslation();
  return (
    <FormSection title={t('procurement.invoices.totals')}>
      <FormTextField
        control={control}
        name="tax_total"
        label={t('procurement.invoices.fields.tax')}
        helper={t('procurement.invoices.fields.taxHelper')}
        keyboardType="decimal-pad"
        required
        ltr
      />
      <FormTextField
        control={control}
        name="total"
        label={t('procurement.invoices.fields.total')}
        helper={t('procurement.invoices.fields.totalHelper')}
        keyboardType="decimal-pad"
        required
        ltr
      />
      <FormTextField
        control={control}
        name="note"
        label={t('procurement.receipts.fields.note')}
        multiline
      />
    </FormSection>
  );
}
