import { type Control, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormDateField, FormSelect, FormSwitch, FormTextField } from '@/components';

import { useProfileChoices } from '../hooks/useProfileChoices';
import type { PersonalDetailsValues } from '../schemas/personalSchemas';
import { ContactDetailsFields } from './ContactDetailsFields';

export interface PersonalDetailsFieldsProps {
  control: Control<PersonalDetailsValues>;
  /** A national ID is recorded: it isn't shown, and stays unless it is replaced or removed. */
  recorded?: boolean;
}

/** An employee's restricted details (D-100), in their own form and when somebody joins. */
export function PersonalDetailsFields({ control, recorded = false }: PersonalDetailsFieldsProps) {
  const { t } = useTranslation();
  const { genders, maritalStatuses } = useProfileChoices();
  const removing = useWatch({ control, name: 'remove_national_id' });
  return (
    <>
      <ContactDetailsFields control={control} />
      <FormTextField
        control={control}
        name="national_id"
        label={t('employees.personal.nationalId')}
        helper={t(`employees.personal.${recorded ? 'nationalIdKept' : 'nationalIdHelper'}`)}
        autoCapitalize="characters"
        autoComplete="off"
        autoCorrect={false}
        editable={!removing}
        ltr
      />
      {recorded && (
        <FormSwitch
          control={control}
          name="remove_national_id"
          label={t('employees.personal.removeNationalId')}
        />
      )}
      <FormDateField
        control={control}
        name="date_of_birth"
        label={t('employees.personal.birth')}
        clearable
      />
      <FormSelect
        control={control}
        name="gender"
        label={t('employees.personal.gender')}
        options={genders}
      />
      <FormSelect
        control={control}
        name="marital_status"
        label={t('employees.personal.maritalStatus')}
        options={maritalStatuses}
      />
      <FormTextField
        control={control}
        name="nationality_code"
        label={t('employees.personal.nationality')}
        helper={t('employees.personal.nationalityHelper')}
        autoCapitalize="characters"
        autoComplete="off"
        maxLength={2}
        ltr
      />
    </>
  );
}
