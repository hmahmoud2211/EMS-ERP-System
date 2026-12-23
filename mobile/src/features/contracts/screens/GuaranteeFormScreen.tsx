import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormSection, FormSelect, FormTextField } from '@/components';

import { useGuaranteeFormScreen } from '../hooks/useGuaranteeFormScreen';

/** A bank guarantee given for a contract: its kind and bank, its amount, the days it runs, and a
 * reminder before it expires. */
export function GuaranteeFormScreen() {
  const { t } = useTranslation();
  const { screen, control, kinds, currencies } = useGuaranteeFormScreen();
  return (
    <FormScreen {...screen}>
      <FormSection>
        <FormSelect
          control={control}
          name="kind"
          label={t('contracts.guarantees.fields.kind')}
          options={kinds}
          required
        />
        <FormTextField
          control={control}
          name="issuer"
          label={t('contracts.guarantees.fields.issuer')}
          required
        />
        <FormTextField
          control={control}
          name="reference"
          label={t('contracts.guarantees.fields.reference')}
          ltr
        />
        <FormSelect
          control={control}
          name="currency_code"
          label={t('contracts.guarantees.fields.currency')}
          options={currencies}
          required
        />
        <FormTextField
          control={control}
          name="amount"
          label={t('contracts.guarantees.fields.amount')}
          keyboardType="decimal-pad"
          ltr
          required
        />
      </FormSection>
      <FormSection title={t('contracts.guarantees.form.days')}>
        <FormDateField
          control={control}
          name="issued_on"
          label={t('contracts.guarantees.fields.issuedOn')}
          clearable
        />
        <FormDateField
          control={control}
          name="expires_on"
          label={t('contracts.guarantees.fields.expiresOn')}
          helper={t('contracts.guarantees.fields.expiresOnHelper')}
          clearable
        />
        <FormTextField
          control={control}
          name="remind_days_before"
          label={t('contracts.guarantees.fields.remindDays')}
          helper={t('contracts.fields.remindHelper')}
          keyboardType="number-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="note"
          label={t('contracts.guarantees.fields.note')}
          multiline
        />
      </FormSection>
    </FormScreen>
  );
}
