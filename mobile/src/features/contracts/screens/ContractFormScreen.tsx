import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormSection, FormTextField } from '@/components';
import { OwnerField } from '@/features/crm';

import { useContractFormScreen } from '../hooks/useContractFormScreen';

/** A contract's terms, while it is a draft or came back from approval. */
export function ContractFormScreen() {
  const { t } = useTranslation();
  const { screen, control, owner, currency, name } = useContractFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <FormSection>
        <FormTextField
          control={control}
          name="title"
          label={t('contracts.fields.title')}
          required
        />
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('contracts.fields.owner')}
          helper={t('contracts.fields.ownerHelper')}
          choice={owner}
        />
        <FormTextField
          control={control}
          name="value"
          label={t('contracts.fields.valueIn', { currency })}
          helper={t('contracts.fields.valueHelper')}
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormDateField
          control={control}
          name="starts_on"
          label={t('contracts.fields.startsOn')}
          clearable
        />
        <FormDateField
          control={control}
          name="ends_on"
          label={t('contracts.fields.endsOn')}
          clearable
        />
      </FormSection>
      <FormSection title={t('contracts.terms.title')}>
        <FormTextField
          control={control}
          name="advance_percent"
          label={t('contracts.fields.advancePercent')}
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="retention_percent"
          label={t('contracts.fields.retentionPercent')}
          helper={t('contracts.fields.retentionHelper')}
          keyboardType="decimal-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="warranty_months"
          label={t('contracts.fields.warrantyMonths')}
          helper={t('contracts.fields.warrantyHelper')}
          keyboardType="number-pad"
          ltr
          required
        />
        <FormTextField
          control={control}
          name="warranty_remind_days_before"
          label={t('contracts.fields.warrantyRemindDays')}
          helper={t('contracts.fields.remindHelper')}
          keyboardType="number-pad"
          ltr
        />
        <FormTextField
          control={control}
          name="payment_terms"
          label={t('contracts.fields.paymentTerms')}
          multiline
        />
      </FormSection>
    </FormScreen>
  );
}
