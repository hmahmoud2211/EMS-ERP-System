import { useTranslation } from 'react-i18next';

import { FormLines, FormRecordPicker, FormScreen, FormSection, FormSelect } from '@/components';
import { joinDetails } from '@/localization';

import type { PurchaseOrderRead } from '../api/orderingApi';
import { useInvoiceForm } from '../hooks/useInvoiceForm';
import { useProcurementText } from '../hooks/useProcurementText';
import { ChargeFields } from './ChargeFields';
import { InvoiceGoods } from './InvoiceGoods';
import { InvoicePaperFields, InvoiceTotalFields } from './InvoicePaperFields';

/** What a supplier's invoice says, for an order, or, with none, for charges alone. */
export function InvoiceForm({ order }: { order: PurchaseOrderRead | null }) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const form = useInvoiceForm(order);
  const { control } = form;
  return (
    <FormScreen
      {...form.screen}
      title={t('procurement.invoices.new')}
      saveLabel={t('procurement.invoices.save')}
      allowed
    >
      <FormSection
        title={order ? joinDetails([order.number, text.named(order.supplier)]) : undefined}
      >
        {!order && (
          <>
            <FormRecordPicker
              control={control}
              name="supplier_id"
              label={t('procurement.invoices.fields.supplier')}
              source={form.suppliers}
              required
            />
            <FormSelect
              control={control}
              name="currency_code"
              label={t('procurement.quotations.fields.currency')}
              options={form.currencies}
              required
            />
          </>
        )}
        <InvoicePaperFields {...form} />
      </FormSection>
      <InvoiceGoods {...form} />
      <FormLines
        title={t('procurement.invoices.chargesTitle')}
        lines={form.charges}
        describe={form.describe}
        renderFields={({ index }) => <ChargeFields control={control} index={index} />}
      />
      <InvoiceTotalFields control={control} />
    </FormScreen>
  );
}
