import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormSelect, FormTextField } from '@/components';

import { CHARGE_KINDS } from '../constants/procurement';
import type { InvoiceValues } from '../schemas/invoiceSchema';

/** What is billed beside goods, such as freight or customs. */
export function ChargeFields({
  control,
  index,
}: {
  control: Control<InvoiceValues>;
  index: number;
}) {
  const { t } = useTranslation();
  const at = `lines.${index}` as const;
  return (
    <>
      <FormSelect
        control={control}
        name={`${at}.kind`}
        label={t('procurement.invoices.charge')}
        options={CHARGE_KINDS.map((value) => ({
          value,
          label: t(`procurement.invoices.charges.${value}`),
        }))}
        required
      />
      <FormTextField
        control={control}
        name={`${at}.amount`}
        label={t('procurement.invoices.fields.amount')}
        keyboardType="decimal-pad"
        required
        ltr
      />
      <FormTextField
        control={control}
        name={`${at}.description`}
        label={t('procurement.requests.line.description')}
      />
    </>
  );
}
