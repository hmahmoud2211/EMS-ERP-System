import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormTextField } from '@/components';

import type { StepFieldsProps } from '../hooks/useStepForm';

/** What a step is of and what it means, the day it happened, and why, for the steps that ask. */
export function StepFields({ control, look, name, earliest, today }: StepFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <AppText tone="secondary">{name}</AppText>
      {look.about && <AppText tone="secondary">{t(look.about)}</AppText>}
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
        <FormTextField control={control} name="reason" label={t(look.reason)} multiline required />
      )}
    </>
  );
}
