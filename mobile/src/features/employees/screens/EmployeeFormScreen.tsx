import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormSection, FormTextField } from '@/components';

import { EmployeePlacementFields } from '../components/EmployeePlacementFields';
import { useEmployeeFormScreen } from '../hooks/useEmployeeFormScreen';

/** A new employee record, or one's details: `/employees/new` or `/[employeeId]/edit`. */
export function EmployeeFormScreen() {
  const { t } = useTranslation();
  const { control, sources, labels, ...screen } = useEmployeeFormScreen();
  return (
    <FormScreen {...screen}>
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
      <EmployeePlacementFields control={control} sources={sources} labels={labels} />
      <FormSection title={t('employees.sections.employment')}>
        <FormDateField
          control={control}
          name="joined_on"
          label={t('employees.fields.joinedOn')}
          required
        />
      </FormSection>
    </FormScreen>
  );
}
