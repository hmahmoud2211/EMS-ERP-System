import { useTranslation } from 'react-i18next';

import { FormScreen, FormSwitch, FormTextField } from '@/components';

import { useContactFormScreen } from '../hooks/useContactFormScreen';

/** Somebody to talk to at a customer: the route says which, or a new one. */
export function ContactFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing } = useContactFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField control={control} name="name" label={t('crm.contacts.name')} required />
      <FormTextField control={control} name="job_title" label={t('crm.contacts.jobTitle')} />
      <FormTextField
        control={control}
        name="mobile"
        label={t('crm.contacts.mobile')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="phone"
        label={t('crm.contacts.phone')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="email"
        label={t('crm.contacts.email')}
        keyboardType="email-address"
        autoCapitalize="none"
        ltr
      />
      <FormSwitch
        control={control}
        name="is_primary"
        label={t('crm.contacts.isPrimary')}
        description={t('crm.contacts.primaryHelper')}
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('crm.contacts.active')}
          description={t('crm.contacts.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
