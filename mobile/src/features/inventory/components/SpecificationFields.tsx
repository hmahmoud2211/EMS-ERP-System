import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, CodeAndNames, FormRadioGroup, FormTextField } from '@/components';

import type { SpecificationRow } from '../hooks/useSpecificationRows';
import type { ProductValues } from '../schemas/productSchema';

export interface SpecificationFieldsProps {
  control: Control<ProductValues>;
  row: Pick<SpecificationRow, 'index' | 'kind' | 'remove'>;
  onClose: () => void;
}

/** The specification being written: its label, and a value of one kind. */
export function SpecificationFields({ control, row, onClose }: SpecificationFieldsProps) {
  const { t } = useTranslation();
  const at = `specifications.${row.index}` as const;
  return (
    <AppCard>
      <CodeAndNames
        control={control}
        code={null}
        english={`${at}.label_en`}
        arabic={`${at}.label_ar`}
        labels={{
          english: t('inventory.specifications.labelEn'),
          arabic: t('inventory.specifications.labelAr'),
        }}
      />
      <FormRadioGroup
        control={control}
        name={`${at}.kind`}
        label={t('inventory.specifications.kind')}
        options={(['text', 'number', 'yes_no'] as const).map((value) => ({
          value,
          label: t(`inventory.specifications.kinds.${value}`),
        }))}
      />
      {row.kind === 'text' && (
        <FormTextField
          control={control}
          name={`${at}.text`}
          label={t('inventory.specifications.value')}
          required
        />
      )}
      {row.kind === 'number' && (
        <>
          <FormTextField
            control={control}
            name={`${at}.number`}
            label={t('inventory.specifications.value')}
            keyboardType="numbers-and-punctuation"
            required
            ltr
          />
          <FormTextField
            control={control}
            name={`${at}.number_unit`}
            label={t('inventory.specifications.unit')}
            helper={t('inventory.specifications.unitHelper')}
            autoCapitalize="none"
            ltr
          />
        </>
      )}
      {row.kind === 'yes_no' && (
        <FormRadioGroup
          control={control}
          name={`${at}.yes_no`}
          label={t('inventory.specifications.value')}
          options={(['yes', 'no'] as const).map((value) => ({
            value,
            label: t(`values.${value}`),
          }))}
        />
      )}
      <AppButton label={t('actions.done')} onPress={onClose} variant="secondary" />
      <AppButton
        label={t('inventory.specifications.remove')}
        onPress={row.remove}
        variant="tertiary"
      />
    </AppCard>
  );
}
