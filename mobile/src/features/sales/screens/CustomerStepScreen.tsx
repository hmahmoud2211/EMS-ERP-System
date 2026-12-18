import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useCustomerStepScreen } from '../hooks/useCustomerStepScreen';

/** The day a quotation was sent to the customer, or the day the customer accepted or declined it
 * and what they said: the route's `step` says which. */
export function CustomerStepScreen() {
  const { t } = useTranslation();
  const { screen, control, step, name, earliest, today } = useCustomerStepScreen();
  const sending = step === 'send';
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <FormDateField
        control={control}
        name={sending ? 'sent_on' : 'answered_on'}
        label={t(sending ? 'sales.fields.sentOn' : 'sales.fields.answeredOn')}
        minimumDate={earliest}
        maximumDate={today}
        required
      />
      {!sending && (
        <FormTextField
          control={control}
          name="note"
          label={t('sales.fields.answerNote')}
          helper={t('sales.fields.answerNoteHelper')}
          multiline
        />
      )}
    </FormScreen>
  );
}
