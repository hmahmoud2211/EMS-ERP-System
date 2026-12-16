import { useTranslation } from 'react-i18next';

import { FormDateField, FormFileUpload, FormSection, FormTextField } from '@/components';

import { PHOTO } from '../constants/choices';
import type { EmployeeFieldsProps } from '../hooks/useEmployeeFields';
import { EmployeePlacementFields } from './EmployeePlacementFields';

/** An employee's record: who they are, how to reach them at work, where they work, and since
 * when. In its own form, and when somebody joins. */
export function EmployeeFields(props: EmployeeFieldsProps) {
  const { t } = useTranslation();
  const { control } = props;
  return (
    <>
      <FormTextField
        control={control}
        name="employee_code"
        label={t('employees.fields.code')}
        required
        autoCapitalize="characters"
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name="full_name_en"
        label={t('employees.fields.nameEn')}
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name="full_name_ar"
        label={t('employees.fields.nameAr')}
        autoComplete="off"
      />
      <FormFileUpload
        control={control}
        name="photo_file_id"
        label={t('employees.fields.photo')}
        purpose={PHOTO}
      />
      <FormSection title={t('employees.sections.contact')}>
        <FormTextField
          control={control}
          name="work_email"
          label={t('employees.fields.email')}
          keyboardType="email-address"
          autoCapitalize="none"
          autoComplete="off"
          ltr
        />
        <FormTextField
          control={control}
          name="work_phone"
          label={t('employees.fields.phone')}
          keyboardType="phone-pad"
          ltr
        />
      </FormSection>
      <EmployeePlacementFields {...props} />
      <FormSection title={t('employees.sections.employment')}>
        <FormDateField
          control={control}
          name="joined_on"
          label={t('employees.fields.joinedOn')}
          required
        />
      </FormSection>
    </>
  );
}
