import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField } from '@/components';

import type { ContactDetailsValues } from '../schemas/personalSchemas';

export interface ContactDetailsFieldsProps<Values extends FieldValues & ContactDetailsValues> {
  control: Control<Values>;
}

/** How to reach an employee outside work: HR's to change, and their own. */
export function ContactDetailsFields<Values extends FieldValues & ContactDetailsValues>({
  control,
}: ContactDetailsFieldsProps<Values>) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name={'personal_email' as Path<Values>}
        label={t('employees.personal.email')}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name={'personal_phone' as Path<Values>}
        label={t('employees.personal.phone')}
        helper={t('profile.phoneHelper')}
        keyboardType="phone-pad"
        ltr
      />
      <FormTextField
        control={control}
        name={'home_address' as Path<Values>}
        label={t('employees.personal.address')}
        autoComplete="off"
        multiline
      />
    </>
  );
}
