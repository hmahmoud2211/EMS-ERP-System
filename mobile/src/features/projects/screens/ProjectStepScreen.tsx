import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useProjectStepScreen } from '../hooks/useProjectStepScreen';

/** The day a project started, was completed, closed, or cancelled, or why it is held: the
 * route's `step` says which. */
export function ProjectStepScreen() {
  const { t } = useTranslation();
  const { screen, control, step, look, name, earliest, today } = useProjectStepScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <AppText tone="secondary">{t(`projects.steps.${step}`)}</AppText>
      {look.day && (
        <FormDateField
          control={control}
          name="on"
          label={t(look.day)}
          minimumDate={earliest}
          maximumDate={today}
          required
        />
      )}
      {look.reason && (
        <FormTextField
          control={control}
          name="reason"
          label={t('projects.fields.reason')}
          multiline
          required
        />
      )}
    </FormScreen>
  );
}
