import type { Control, UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRadioGroup, FormTextField } from '@/components';

import { useProcurementText } from '../hooks/useProcurementText';
import type { PurchaseRequestValues, RequestLineValues } from '../schemas/requestSchemas';
import { RequestLineWhat } from './RequestLineWhat';

export interface RequestLineFieldsProps {
  control: Control<PurchaseRequestValues>;
  setValue: UseFormSetValue<PurchaseRequestValues>;
  index: number;
  line: RequestLineValues;
  /** Whether the user may choose from the catalogue. */
  seesProducts: boolean;
}

/** The line being written: a product, or something described, then how much and for about what. */
export function RequestLineFields({ seesProducts, ...props }: RequestLineFieldsProps) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { control, index, line } = props;
  const at = `lines.${index}` as const;
  const unit = line.kind === 'described' ? line.unit : line.product?.unit;
  return (
    <>
      {seesProducts && (
        <FormRadioGroup
          control={control}
          name={`${at}.kind`}
          label={t('procurement.requests.line.kind')}
          options={(['product', 'described'] as const).map((value) => ({
            value,
            label: t(`procurement.requests.line.${value}`),
          }))}
        />
      )}
      <RequestLineWhat {...props} />
      <FormTextField
        control={control}
        name={`${at}.quantity`}
        label={
          unit
            ? t('procurement.requests.line.quantityIn', { unit: text.unit(unit) })
            : t('procurement.requests.line.quantity')
        }
        keyboardType="decimal-pad"
        required
        ltr
      />
      <FormTextField
        control={control}
        name={`${at}.estimated_unit_price`}
        label={t('procurement.requests.line.price')}
        helper={t('procurement.requests.line.priceHelper')}
        keyboardType="decimal-pad"
        ltr
      />
      <FormTextField
        control={control}
        name={`${at}.note`}
        label={t('procurement.requests.line.note')}
        multiline
      />
    </>
  );
}
