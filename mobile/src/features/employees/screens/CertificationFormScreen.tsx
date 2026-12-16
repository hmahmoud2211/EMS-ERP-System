import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormTextField } from '@/components';

import { PapersField } from '../components/PapersField';
import { useCertificationFormScreen } from '../hooks/useEducationFormScreens';

/** An employee's new certificate, or one of them: the route says which. */
export function CertificationFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useCertificationFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="name"
        label={t('employees.certifications.name')}
        autoComplete="off"
        required
      />
      <FormTextField
        control={control}
        name="issuer"
        label={t('employees.certifications.issuer')}
        autoComplete="off"
      />
      <FormTextField
        control={control}
        name="credential_number"
        label={t('employees.certifications.number')}
        autoComplete="off"
        ltr
      />
      <FormDateField
        control={control}
        name="issued_on"
        label={t('employees.certifications.issuedOn')}
        clearable
      />
      <FormDateField
        control={control}
        name="expires_on"
        label={t('employees.certifications.expiresOn')}
        clearable
      />
      <FormTextField
        control={control}
        name="remind_days_before"
        label={t('employees.parts.remind')}
        helper={t('employees.parts.remindHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
      <PapersField control={control} name="file_ids" />
    </FormScreen>
  );
}
