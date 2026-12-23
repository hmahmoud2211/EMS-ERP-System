import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useContractStepScreen } from '../hooks/useContractStepScreen';

const DAY_LABELS = {
  sign: 'contracts.fields.signedOn',
  complete: 'contracts.fields.completedOn',
  terminate: 'contracts.fields.terminatedOn',
} as const;

/** The day a contract was signed, completed, or terminated, and why it was terminated: the
 * route's `step` says which. */
export function ContractStepScreen() {
  const { t } = useTranslation();
  const { screen, control, step, name, earliest, today } = useContractStepScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <AppText tone="secondary">{t(`contracts.steps.${step}`)}</AppText>
      <FormDateField
        control={control}
        name="day"
        label={t(DAY_LABELS[step])}
        minimumDate={earliest}
        maximumDate={today}
        required
      />
      {step === 'terminate' && (
        <FormTextField
          control={control}
          name="reason"
          label={t('contracts.fields.terminationReason')}
          multiline
          required
        />
      )}
    </FormScreen>
  );
}
