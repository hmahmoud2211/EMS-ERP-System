import { useTranslation } from 'react-i18next';

import { AppText, FormScreen, FormTextField } from '@/components';

import { ProjectFields } from '../components/ProjectFields';
import { useProjectFormScreen } from '../hooks/useProjectFormScreen';

/** A project's details, until it is closed or cancelled. */
export function ProjectFormScreen() {
  const { t } = useTranslation();
  const { screen, control, choices, number } = useProjectFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{number}</AppText>
      <FormTextField control={control} name="name" label={t('projects.fields.name')} required />
      <ProjectFields
        control={control}
        choices={choices}
        managerHelper={t('projects.fields.managerStays')}
      />
    </FormScreen>
  );
}
