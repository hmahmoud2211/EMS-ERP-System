import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormTextField } from '@/components';

import { useExperienceFormScreen } from '../hooks/useWorkFormScreens';

/** A place an employee worked before, new or recorded: the route says which. */
export function ExperienceFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useExperienceFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="employer"
        label={t('employees.experiences.employer')}
        autoComplete="off"
        required
      />
      <FormTextField
        control={control}
        name="job_title"
        label={t('employees.experiences.jobTitle')}
        autoComplete="off"
        required
      />
      <FormDateField
        control={control}
        name="starts_on"
        label={t('employees.experiences.from')}
        required
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('employees.experiences.to')}
        helper={t('employees.experiences.toHelper')}
        clearable
      />
      <FormTextField
        control={control}
        name="summary"
        label={t('employees.experiences.summary')}
        multiline
      />
    </FormScreen>
  );
}
