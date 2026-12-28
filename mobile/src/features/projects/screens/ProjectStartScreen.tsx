import { useTranslation } from 'react-i18next';

import { AppText, FormScreen, FormTextField } from '@/components';

import { ProjectFields } from '../components/ProjectFields';
import { ProjectSource } from '../components/ProjectSource';
import { useProjectStartScreen } from '../hooks/useProjectStartScreen';

/** A new project, from a signed contract or without one. It begins in planning. */
export function ProjectStartScreen() {
  const { t } = useTranslation();
  const { screen, choices, ...source } = useProjectStartScreen();
  const { control, fromContract } = source;
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('projects.start.about')}</AppText>
      <ProjectSource {...source} />
      <FormTextField
        control={control}
        name="name"
        label={t('projects.fields.name')}
        helper={fromContract ? t('projects.fields.nameHelper') : undefined}
        required={!fromContract}
      />
      <ProjectFields
        control={control}
        choices={choices}
        managerHelper={t('projects.fields.managerHelper')}
        daysHelper={fromContract ? t('projects.fields.daysHelper') : undefined}
      />
    </FormScreen>
  );
}
