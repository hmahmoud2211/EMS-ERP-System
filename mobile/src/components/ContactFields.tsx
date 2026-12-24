import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { ContactValues } from '@/validation/contacts';

import { FormSwitch } from './FormSwitch';
import { FormTextField } from './FormTextField';

export interface ContactFieldsProps {
  control: Control<ContactValues>;
  /** Whether it is kept already: then it can be marked that they left. */
  editing: boolean;
}

/** The fields of somebody to talk to at a customer or a supplier (`createContactSchema`). */
export function ContactFields({ control, editing }: ContactFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField control={control} name="name" label={t('contacts.name')} required />
      <FormTextField control={control} name="job_title" label={t('contacts.jobTitle')} />
      <FormTextField
        control={control}
        name="mobile"
        label={t('contacts.mobile')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="phone"
        label={t('contacts.phone')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name="email"
        label={t('contacts.email')}
        keyboardType="email-address"
        autoCapitalize="none"
        ltr
      />
      <FormSwitch
        control={control}
        name="is_primary"
        label={t('contacts.isPrimary')}
        description={t('contacts.primaryHelper')}
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('contacts.active')}
          description={t('contacts.activeHelper')}
        />
      )}
    </>
  );
}
