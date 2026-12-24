import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRadioGroup,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import type { RequestFieldsProps } from '../hooks/usePurchaseRequestFormScreen';

/** What a purchase request is for, by when, and why. */
export function RequestFields({ control, origin, ...props }: RequestFieldsProps) {
  const { t } = useTranslation();
  return (
    <FormSection>
      <FormTextField
        control={control}
        name="title"
        label={t('procurement.requests.fields.title')}
        helper={t('procurement.requests.fields.titleHelper')}
        required
      />
      {origin && props.origins.length > 0 && (
        <FormRadioGroup
          control={control}
          name="origin"
          label={t('procurement.requests.fields.origin')}
          options={props.origins}
        />
      )}
      {origin === 'department' && (
        <FormRecordPicker
          control={control}
          name="department_id"
          label={t('procurement.requests.fields.department')}
          source={props.departments}
          required
        />
      )}
      {origin === 'warehouse' && (
        <FormRecordPicker
          control={control}
          name="warehouse_id"
          label={t('procurement.requests.fields.warehouse')}
          source={props.warehouses}
          required
        />
      )}
      <FormDateField
        control={control}
        name="needed_by"
        label={t('procurement.requests.fields.neededBy')}
        clearable
      />
      <FormSelect
        control={control}
        name="currency_code"
        label={t('procurement.requests.fields.currency')}
        options={props.currencies}
        required
      />
      <FormTextField
        control={control}
        name="reason"
        label={t('procurement.requests.fields.reason')}
        multiline
      />
    </FormSection>
  );
}
