import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormRadioGroup,
  FormRecordPicker,
  FormSection,
  FormTextField,
} from '@/components';

import type { ProductFieldsProps } from '../hooks/useProductFormScreen';
import { BarcodeField } from './BarcodeField';

/** What a product is, how it is counted in stock, and what is written on it. */
export function ProductFields({ control, kinds, trackings, sources, labels }: ProductFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        <FormRadioGroup
          control={control}
          name="kind"
          label={t('inventory.products.fields.kind')}
          options={kinds}
        />
        <CodeAndNames control={control} code={null} />
        <FormRecordPicker
          control={control}
          name="category_id"
          label={t('inventory.products.fields.category')}
          source={sources.categories}
          valueLabel={labels.category}
          required
        />
        <FormTextField
          control={control}
          name="description"
          label={t('inventory.products.fields.description')}
          multiline
        />
      </FormSection>
      <FormSection title={t('inventory.products.counting')}>
        <FormRecordPicker
          control={control}
          name="unit_id"
          label={t('inventory.products.fields.unit')}
          source={sources.units}
          valueLabel={labels.unit}
          required
        />
        {trackings && (
          <FormRadioGroup
            control={control}
            name="tracking"
            label={t('inventory.products.fields.tracking')}
            helper={t('inventory.products.trackingHelper')}
            options={trackings}
          />
        )}
      </FormSection>
      <FormSection title={t('inventory.products.identity')}>
        <FormRecordPicker
          control={control}
          name="manufacturer_id"
          label={t('inventory.products.fields.manufacturer')}
          source={sources.manufacturers}
          valueLabel={labels.manufacturer}
          clearable
        />
        <FormTextField
          control={control}
          name="brand"
          label={t('inventory.products.fields.brand')}
        />
        <FormTextField
          control={control}
          name="model_number"
          label={t('inventory.products.fields.model')}
          ltr
        />
        <FormTextField
          control={control}
          name="part_number"
          label={t('inventory.products.fields.part')}
          ltr
        />
        <BarcodeField control={control} />
      </FormSection>
    </>
  );
}
