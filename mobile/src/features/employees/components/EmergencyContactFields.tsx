import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormSelect, FormTextField } from '@/components';

import { useProfileChoices } from '../hooks/useProfileChoices';
import type { EmergencyContactValues } from '../schemas/personalSchemas';

export interface EmergencyContactFieldsProps<Values extends FieldValues> {
  control: Control<Values>;
  /** Where the fields stand in the form, such as `emergency_contacts.0.` in a list of them. */
  prefix?: string;
}

/** Who to call in an emergency: in its own form, and when somebody joins. */
export function EmergencyContactFields<Values extends FieldValues>({
  control,
  prefix = '',
}: EmergencyContactFieldsProps<Values>) {
  const { t } = useTranslation();
  const { relationships } = useProfileChoices();
  const at = (field: keyof EmergencyContactValues) => `${prefix}${field}` as Path<Values>;
  return (
    <>
      <FormTextField
        control={control}
        name={at('name')}
        label={t('employees.contacts.name')}
        autoComplete="off"
        required
      />
      <FormSelect
        control={control}
        name={at('relationship')}
        label={t('employees.contacts.relationship')}
        options={relationships}
        required
      />
      <FormTextField
        control={control}
        name={at('phone')}
        label={t('employees.contacts.phone')}
        helper={t('profile.phoneHelper')}
        keyboardType="phone-pad"
        required
        ltr
      />
      <FormTextField
        control={control}
        name={at('other_phone')}
        label={t('employees.contacts.otherPhone')}
        keyboardType="phone-pad"
        ltr
      />
    </>
  );
}
