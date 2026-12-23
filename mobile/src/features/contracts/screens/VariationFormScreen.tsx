import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormSection, FormTextField } from '@/components';

import { useVariationFormScreen } from '../hooks/useVariationFormScreen';

/** A variation order: what it changes in its contract's value and end, what it costs, and when
 * what it adds is billed. */
export function VariationFormScreen() {
  const { t } = useTranslation();
  const { screen, control, costs, currency, name } = useVariationFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <FormSection>
        <FormTextField
          control={control}
          name="title"
          label={t('contracts.variations.fields.title')}
          required
        />
        <FormTextField
          control={control}
          name="description"
          label={t('contracts.variations.fields.description')}
          multiline
        />
      </FormSection>
      <FormSection title={t('contracts.variations.form.change')}>
        <FormTextField
          control={control}
          name="amount"
          label={t('contracts.variations.fields.amountIn', { currency })}
          helper={t('contracts.variations.fields.amountHelper')}
          keyboardType="numbers-and-punctuation"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="extension_days"
          label={t('contracts.variations.fields.extensionDays')}
          keyboardType="number-pad"
          ltr
          required
        />
        {costs && (
          <FormTextField
            control={control}
            name="cost_estimate"
            label={t('contracts.variations.fields.costEstimateIn', { currency })}
            helper={t('contracts.variations.fields.costEstimateHelper')}
            keyboardType="decimal-pad"
            ltr
          />
        )}
        <FormDateField
          control={control}
          name="bill_on"
          label={t('contracts.variations.fields.billOn')}
          helper={t('contracts.variations.fields.billOnHelper')}
          clearable
        />
      </FormSection>
    </FormScreen>
  );
}
