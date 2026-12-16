import { useTranslation } from 'react-i18next';

import { FormScreen, FormSelect, FormTextField } from '@/components';

import { PapersField } from '../components/PapersField';
import { useQualificationFormScreen } from '../hooks/useEducationFormScreens';
import { useProfileChoices } from '../hooks/useProfileChoices';

/** An employee's new qualification, or one of them: the route says which. */
export function QualificationFormScreen() {
  const { t } = useTranslation();
  const { qualificationLevels } = useProfileChoices();
  const { screen, control } = useQualificationFormScreen();
  return (
    <FormScreen {...screen}>
      <FormSelect
        control={control}
        name="level"
        label={t('employees.qualifications.level')}
        options={qualificationLevels}
        required
      />
      <FormTextField
        control={control}
        name="title"
        label={t('employees.qualifications.name')}
        helper={t('employees.qualifications.nameHelper')}
        autoComplete="off"
        required
      />
      <FormTextField
        control={control}
        name="institution"
        label={t('employees.qualifications.institution')}
        autoComplete="off"
      />
      <FormTextField
        control={control}
        name="completed_year"
        label={t('employees.qualifications.year')}
        keyboardType="number-pad"
        maxLength={4}
        ltr
      />
      <PapersField control={control} name="file_ids" />
    </FormScreen>
  );
}
